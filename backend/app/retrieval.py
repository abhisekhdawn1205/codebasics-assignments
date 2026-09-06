"""LangChain BaseRetriever backed by Qdrant-native hybrid search and reranking."""
from qdrant_client import QdrantClient, models
from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain.chains.retrieval import create_retrieval_chain
from langchain_core.prompts import ChatPromptTemplate
from .config import settings
from .rbac import Role
from .llm import groq_llm


class HybridRetriever(BaseRetriever):
    """Only returns documents eligible for this role at the Qdrant query layer."""
    role: Role
    candidate_limit: int = 10
    final_limit: int = 3
    client: object | None = None
    _embedder: object | None = None
    _reranker: object | None = None

    def model_post_init(self, __context) -> None:
        if self.client is None:
            self.client = QdrantClient(url=settings.qdrant_url)

    @property
    def embedder(self):
        if self._embedder is None:
            from fastembed import TextEmbedding, SparseTextEmbedding
            self._embedder = (TextEmbedding("BAAI/bge-small-en-v1.5"), SparseTextEmbedding("Qdrant/bm25"))
        return self._embedder

    def _role_filter(self) -> models.Filter:
        # This filter is passed to every Qdrant prefetch, never post-filtered.
        return models.Filter(must=[models.FieldCondition(key="access_roles", match=models.MatchValue(value=self.role.value))])

    def _hybrid_search(self, question: str) -> list[Document]:
        dense_model, sparse_model = self.embedder
        dense = next(iter(dense_model.embed([question]))).tolist()
        sparse = next(iter(sparse_model.embed([question])))
        response = self.client.query_points(
            collection_name=settings.qdrant_collection,
            prefetch=[
                models.Prefetch(query=dense, using="dense", filter=self._role_filter(), limit=self.candidate_limit),
                models.Prefetch(query=models.SparseVector(indices=sparse.indices.tolist(), values=sparse.values.tolist()), using="bm25", filter=self._role_filter(), limit=self.candidate_limit),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF), limit=self.candidate_limit, with_payload=True,
        )
        return [Document(page_content=p.payload["text"], metadata={key: p.payload[key] for key in ("source_document", "section_title", "collection", "access_roles")}) for p in response.points]

    def _rerank(self, question: str, candidates: list[Document]) -> list[Document]:
        if not candidates:
            return []
        if self._reranker is None:
            from sentence_transformers import CrossEncoder
            self._reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        scores = self._reranker.predict([(question, c.page_content) for c in candidates])
        return [chunk for _, chunk in sorted(zip(scores, candidates), key=lambda item: item[0], reverse=True)[:self.final_limit]]

    def _get_relevant_documents(self, query: str, *, run_manager: CallbackManagerForRetrieverRun) -> list[Document]:
        return self._rerank(query, self._hybrid_search(query))


def build_retrieval_chain(role: Role):
    """Modern LangChain retrieval chain; it receives only reranked Documents."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Answer only from the authorized context. Be concise, do not invent facts, and cite source document names inline. If context is insufficient, say so.\n\n{context}"),
        ("human", "{input}"),
    ])
    answer_chain = create_stuff_documents_chain(groq_llm(), prompt)
    return create_retrieval_chain(HybridRetriever(role=role), answer_chain)
