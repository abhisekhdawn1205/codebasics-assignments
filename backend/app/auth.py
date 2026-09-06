from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from .config import settings
from .rbac import DEMO_USERS, Role, accessible_collections

bearer = HTTPBearer(auto_error=False)


def authenticate(username: str, password: str) -> Role:
    entry = DEMO_USERS.get(username)
    if not entry or password != entry[0]:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid demo credentials")
    return entry[1]


def issue_token(role: Role) -> str:
    return jwt.encode({"sub": role.value}, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def current_role(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Role:
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    try:
        role = Role(jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=[settings.jwt_algorithm])["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid session")
    return role

