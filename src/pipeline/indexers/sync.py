import hashlib
import logging
from collections.abc import Callable
from dataclasses import dataclass

from indexers import client, embedding

logger = logging.getLogger(__name__)
LOAD_CHUNK = 500


@dataclass(frozen=True)
class IndexSpec:
    index: str
    id_field: str
    load_versions: Callable
    load_documents: Callable
    build_text: Callable | None = None
    text_version: int = 1


def hash_prefix(spec, embedder):
    return f"{embedder.MODEL}:{spec.text_version}:"


def hash_text(spec, embedder, text):
    return hash_prefix(spec, embedder) + hashlib.sha256(text.encode()).hexdigest()


def attach_embeddings(spec, documents, indexed, embedder):
    pending = []
    for document in documents:
        text = spec.build_text(document)
        text_hash = hash_text(spec, embedder, text)
        state = indexed.get(document[spec.id_field])
        if state and state["embedding_hash"] == text_hash:
            continue
        document["embedding"] = None
        document["embedding_hash"] = None if text else text_hash
        if text:
            pending.append((document, text, text_hash))
    if not pending or not embedder.configured():
        return 0
    try:
        vectors = embedder.embed([text for _, text, _ in pending])
    except embedder.EmbeddingError as error:
        logger.warning("%s %s 문서를 벡터 없이 색인하고 다음 실행에서 다시 만듭니다.", error, spec.index)
        return 0
    for (document, _, text_hash), vector in zip(pending, vectors, strict=True):
        document["embedding"] = vector
        document["embedding_hash"] = text_hash
    return len(vectors)


def find_outdated_embeddings(spec, alive, indexed, embedder):
    if spec.build_text is None or not embedder.configured():
        return set()
    prefix = hash_prefix(spec, embedder)
    return {
        id_
        for id_, state in indexed.items()
        if id_ in alive and not (state["embedding_hash"] or "").startswith(prefix)
    }


def sync(conn, spec, es=client, embedder=embedding):
    if not es.index_exists(spec.index):
        raise client.ElasticsearchError(
            f"{spec.index} 색인이 없습니다. infra/elasticsearch/create-indices.sh를 먼저 실행해야 합니다."
        )
    alive = spec.load_versions(conn)
    indexed = es.search_states(spec.index, spec.id_field)
    changed = {id_ for id_, version in alive.items() if id_ not in indexed or indexed[id_]["version"] != version}
    to_index = sorted(changed | find_outdated_embeddings(spec, alive, indexed, embedder))
    to_delete = sorted(set(indexed) - set(alive))
    failures = []
    written = 0
    embedded = 0
    for start in range(0, len(to_index), LOAD_CHUNK):
        documents = spec.load_documents(conn, to_index[start:start + LOAD_CHUNK])
        if not documents:
            continue
        if spec.build_text is not None:
            embedded += attach_embeddings(spec, documents, indexed, embedder)
        failures += es.bulk(
            [
                (
                    {"update": {"_index": spec.index, "_id": document[spec.id_field]}},
                    {"doc": document, "doc_as_upsert": True},
                )
                for document in documents
            ]
        )
        written += len(documents)
    if to_delete:
        failures += es.bulk([({"delete": {"_index": spec.index, "_id": id_}},) for id_ in to_delete])
    if failures:
        logger.error("%s 색인에 실패한 문서가 있습니다: %s", spec.index, failures[:5])
        raise client.ElasticsearchError(f"{spec.index} 문서 {len(failures)}건의 색인에 실패했습니다.")
    return {"indexed": written, "deleted": len(to_delete), "embedded": embedded}
