from app.rbac import Role, accessible_collections
from app.retrieval import HybridRetriever


def test_retrieval_filter_is_qdrant_native():
    query_filter = HybridRetriever(role=Role.NURSE)._role_filter()
    condition = query_filter.must[0]
    assert condition.key == "access_roles"
    assert condition.match.value == "nurse"


def test_nurse_cannot_access_restricted_collections():
    accessible = accessible_collections(Role.NURSE)
    assert "billing" not in accessible
    assert "equipment" not in accessible
    assert "clinical" not in accessible
