"""LangChain prompt and Groq chat-model boundary."""
from langchain_groq import ChatGroq
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from .config import settings


def groq_llm() -> ChatGroq:
    """Return the single cloud-LLM interface used by the application."""
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is required. Add it to backend/.env.")
    return ChatGroq(model=settings.groq_model, api_key=settings.groq_api_key, temperature=0)


def prompt_chain(system: str):
    """A reusable PromptTemplate -> ChatGroq -> string-output LangChain chain."""
    prompt = ChatPromptTemplate.from_messages([("system", system), ("human", "{input}")])
    return prompt | groq_llm() | StrOutputParser()
