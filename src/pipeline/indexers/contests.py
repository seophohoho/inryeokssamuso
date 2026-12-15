import logging

from indexers import client, repository

logger = logging.getLogger(__name__)
INDEX = "contests"
LOAD_CHUNK = 500


def sync(conn, es=client, repo=repository):
    if not es.index_exists(INDEX):
        raise client.ElasticsearchError(
            "contests 색인이 없습니다. infra/elasticsearch/create-indices.sh를 먼저 실행해야 합니다."
        )
    alive = repo.load_versions(conn)
    indexed = es.search_versions(INDEX)
    to_index = sorted(id_ for id_, version in alive.items() if indexed.get(id_) != version)
    to_delete = sorted(set(indexed) - set(alive))
    actions = []
    for start in range(0, len(to_index), LOAD_CHUNK):
        for document in repo.load_documents(conn, to_index[start:start + LOAD_CHUNK]):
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
    return {"indexed": len(to_index), "deleted": len(to_delete)}
