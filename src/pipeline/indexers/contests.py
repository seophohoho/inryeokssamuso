import logging

from indexers import client, embedding, repository

logger = logging.getLogger(__name__)
INDEX = "contests"
LOAD_CHUNK = 500
DEV_FILTER = [{"term": {"is_dev_related": True}}]


def attach_embeddings(documents, embedder):
    targets = [document for document in documents if document.get("is_dev_related") is True]
    for document in documents:
        if document.get("is_dev_related") is not True:
            document["embedding"] = None
    if not targets:
        return 0
    try:
        vectors = embedder.embed([embedder.build_text(document) for document in targets])
    except embedder.EmbeddingError as error:
        logger.warning("%s 임베딩 없이 색인하고 다음 실행에서 다시 만듭니다.", error)
        for document in targets:
            document["embedding"] = None
        return 0
    for document, vector in zip(targets, vectors):
        document["embedding"] = vector
    return len(vectors)


def sync(conn, es=client, repo=repository, embedder=embedding):
    if not es.index_exists(INDEX):
        raise client.ElasticsearchError(
            "contests 색인이 없습니다. infra/elasticsearch/create-indices.sh를 먼저 실행해야 합니다."
        )
    alive = repo.load_versions(conn)
    indexed = es.search_versions(INDEX)
    changed = {id_ for id_, version in alive.items() if indexed.get(id_) != version}
    to_delete = sorted(set(indexed) - set(alive))
    can_embed = embedder.configured()
    missing = set()
    if can_embed:
        missing = (set(es.search_missing_embedding(INDEX, DEV_FILTER)) & set(alive)) - changed
    to_index = sorted(changed | missing)
    actions = []
    embedded = 0
    for start in range(0, len(to_index), LOAD_CHUNK):
        documents = repo.load_documents(conn, to_index[start:start + LOAD_CHUNK])
        if can_embed and documents:
            embedded += attach_embeddings(documents, embedder)
        for document in documents:
            actions.append(
                (
                    {"update": {"_index": INDEX, "_id": document["id"]}},
                    {"doc": document, "doc_as_upsert": True},
                )
            )
    for id_ in to_delete:
        actions.append(({"delete": {"_index": INDEX, "_id": id_}},))
    failures = es.bulk(actions) if actions else []
    if failures:
        logger.error("색인에 실패한 문서가 있습니다: %s", failures[:5])
        raise client.ElasticsearchError(f"문서 {len(failures)}건의 색인에 실패했습니다.")
    return {"indexed": len(to_index), "deleted": len(to_delete), "embedded": embedded}
