"""One-time structural ingestion into Qdrant.

Docling is used where installed. The small fallback retains PDF page/heading context
so a developer can bootstrap without downloading Docling models.
"""
import hashlib
import re
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
from qdrant_client import QdrantClient, models
from .config import settings
from .rbac import Role
from .retrieval import HybridRetriever

COLLECTION_ROLES = {
    "general": [role.value for role in Role],
    "clinical": ["doctor", "admin"],
    "nursing": ["nurse", "doctor", "admin"],
    "billing": ["billing_executive", "admin"],
    "equipment": ["technician", "admin"],
}


def _fallback_sections(path: Path) -> list[tuple[str, str, str]]:
    if path.suffix.lower() == ".md":
        raw = path.read_text(encoding="utf-8")
    else:
        import pdfplumber
        with pdfplumber.open(path) as pdf:
            raw = "\n".join(page.extract_text() or "" for page in pdf.pages)
    section = "Document overview"
    out: list[tuple[str, str, str]] = []
    buffer: list[str] = []
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        is_heading = line.startswith("#") or (len(line) < 100 and (line.isupper() or re.match(r"^\d+(?:\.\d+)*\s+", line)))
        if is_heading:
            if buffer:
                out.extend(_token_chunks(" ".join(buffer), section, "text"))
            section, buffer = line.lstrip("# "), []
        else:
            buffer.append(line)
    if buffer:
        out.extend(_token_chunks(" ".join(buffer), section, "text"))
    return out


def _token_chunks(text: str, section: str, kind: str, size: int = 180, overlap: int = 30) -> list[tuple[str, str, str]]:
    words, result = text.split(), []
    for start in range(0, len(words), size - overlap):
        body = " ".join(words[start:start + size])
        if body:
            # Parent heading is intentionally in the embedded text as well as payload.
            result.append((section, f"Section: {section}\n\n{body}", kind))
        if start + size >= len(words):
            break
    return result


def structural_sections(path: Path) -> list[tuple[str, str, str]]:
    """Docling hook; fallback preserves a usable hierarchy during local demos."""
    try:
        from docling.document_converter import DocumentConverter
        document = DocumentConverter().convert(str(path)).document
        markdown = document.export_to_markdown()
        temporary = path.with_suffix(path.suffix + ".parsed.md")
        temporary.write_text(markdown, encoding="utf-8")
        try:
            return _fallback_sections(temporary)
        finally:
            temporary.unlink(missing_ok=True)
    except ImportError:
        return _fallback_sections(path)


def recreate_collection(client: QdrantClient) -> None:
    if client.collection_exists(settings.qdrant_collection):
        client.delete_collection(settings.qdrant_collection)
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config={"dense": models.VectorParams(size=384, distance=models.Distance.COSINE)},
        sparse_vectors_config={"bm25": models.SparseVectorParams(index=models.SparseIndexParams(on_disk=False))},
    )


def ingest(data_dir: Path | None = None) -> int:
    data_dir = data_dir or settings.data_dir
    retriever = HybridRetriever(role=Role.ADMIN)
    client = retriever.client
    recreate_collection(client)
    dense_model, sparse_model = retriever.embedder
    records = []
    for path in data_dir.rglob("*"):
        if path.suffix.lower() not in {".pdf", ".md"}:
            continue
        collection = path.parent.name
        if collection not in COLLECTION_ROLES:
            continue
        for number, (section, text, chunk_type) in enumerate(structural_sections(path)):
            records.append((path, collection, number, section, text, chunk_type))
    dense_vectors = list(dense_model.embed([row[4] for row in records]))
    sparse_vectors = list(sparse_model.embed([row[4] for row in records]))
    points = []
    for row, dense, sparse in zip(records, dense_vectors, sparse_vectors):
        path, collection, number, section, text, chunk_type = row
        payload = {"source_document": path.name, "collection": collection, "access_roles": COLLECTION_ROLES[collection], "section_title": section, "chunk_type": chunk_type, "text": text}
        point_id = str(uuid5(NAMESPACE_URL, f"{path}:{number}:{hashlib.sha1(text.encode()).hexdigest()}"))
        points.append(models.PointStruct(id=point_id, vector={"dense": dense.tolist(), "bm25": models.SparseVector(indices=sparse.indices.tolist(), values=sparse.values.tolist())}, payload=payload))
    client.upsert(settings.qdrant_collection, points=points, wait=True)
    return len(points)


if __name__ == "__main__":
    print(f"Indexed {ingest()} chunks into {settings.qdrant_collection}.")
