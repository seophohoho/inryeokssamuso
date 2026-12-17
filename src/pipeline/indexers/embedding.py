import json
import os
import urllib.error
import urllib.request

DEFAULT_BASE_URL = "https://gms.ssafy.io/gmsapi/api.openai.com/v1"
MODEL = "text-embedding-3-small"
DIMENSIONS = 1536
BATCH_SIZE = 100
MAX_CHARS = 6000
KIND_LABELS = {"CONTEST": "공모전", "HACKATHON": "해커톤", "EVENT": "행사", "OTHER": "기타"}


class EmbeddingError(Exception):
    pass


def configured():
    return bool(os.environ.get("LLM_API_KEY"))


def build_text(document):
    technologies = ", ".join(item["name"] for item in document.get("technologies") or [])
    parts = (
        ("제목", document.get("source_title")),
        ("주최", document.get("organizer")),
        ("종류", KIND_LABELS.get(document.get("kind"))),
        ("기술", technologies),
        ("요약", document.get("summary")),
        ("설명", document.get("source_description")),
    )
    text = "\n".join(f"{label}: {value}" for label, value in parts if value)
    return text[:MAX_CHARS]


def _request(texts, timeout=60):
    base_url = (os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    request = urllib.request.Request(
        f"{base_url}/embeddings",
        data=json.dumps({"model": MODEL, "input": texts}).encode(),
        headers={
            "Authorization": f"Bearer {os.environ.get('LLM_API_KEY', '')}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())["data"]


def embed(texts):
    vectors = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start:start + BATCH_SIZE]
        try:
            rows = sorted(_request(batch), key=lambda row: row["index"])
            batch_vectors = [row["embedding"] for row in rows]
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError) as error:
            raise EmbeddingError(f"임베딩 호출에 실패했습니다: {type(error).__name__}") from error
        if len(batch_vectors) != len(batch) or any(len(vector) != DIMENSIONS for vector in batch_vectors):
            raise EmbeddingError("임베딩 응답의 개수나 차원이 맞지 않습니다.")
        vectors.extend(batch_vectors)
    return vectors
