from fastapi import FastAPI, Depends, HTTPException
from .auth import authenticate, current_role, issue_token
from .rbac import ANALYTICS_ROLES, Role, accessible_collections
from .retrieval import build_retrieval_chain
from .schemas import ChatRequest, ChatResponse, LoginRequest, LoginResponse, Source
from .sql_rag import sql_rag_chain

app = FastAPI(title="MediBot", version="1.0.0")


def looks_analytical(question: str) -> bool:
    markers = ("how many", "count", "total", "average", "most ", "least ", "trend", "last month")
    return any(marker in question.lower() for marker in markers)


@app.get("/health")
def health(): return {"status": "ok"}


@app.post("/login", response_model=LoginResponse)
def login(body: LoginRequest):
    role = authenticate(body.username, body.password)
    return LoginResponse(access_token=issue_token(role), role=role, collections=accessible_collections(role))


@app.get("/collections/{role}")
def collections(role: Role): return {"role": role, "collections": accessible_collections(role)}


@app.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, role: Role = Depends(current_role)):
    if looks_analytical(body.question):
        if role not in ANALYTICS_ROLES:
            raise HTTPException(403, detail=f"As a {role.value}, analytical database access is not available. You can search: {', '.join(accessible_collections(role))}.")
        return ChatResponse(answer=sql_rag_chain(body.question), retrieval_type="sql_rag", role=role)
    result = build_retrieval_chain(role).invoke({"input": body.question})
    chunks = result["context"]
    if not chunks:
        return ChatResponse(answer=f"I could not find an authorized source for that request. As a {role.value}, I can only answer from: {', '.join(accessible_collections(role))}.", retrieval_type="hybrid_rag", role=role)
    sources = [Source(source_document=c.metadata["source_document"], section_title=c.metadata["section_title"], collection=c.metadata["collection"]) for c in chunks]
    return ChatResponse(answer=result["answer"], sources=sources, retrieval_type="hybrid_rag", role=role)
