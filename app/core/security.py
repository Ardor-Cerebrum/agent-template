"""
Security module for A2A protocol authentication.

This module provides Bearer token authentication for A2A endpoints.
"""

import logging

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings

logger = logging.getLogger(__name__)

# HTTP Bearer security scheme
bearer_scheme = HTTPBearer(auto_error=False)


class AuthenticationError(HTTPException):
    """Custom authentication error."""

    def __init__(self, detail: str = "Authentication required"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "AUTH_REQUIRED", "message": detail},
            headers={"WWW-Authenticate": "Bearer"},
        )


class AuthorizationError(HTTPException):
    """Custom authorization error."""

    def __init__(self, detail: str = "Access denied"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ACCESS_DENIED", "message": detail},
        )


async def verify_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str | None:
    """
    Verify Bearer token for protected A2A endpoints.

    Args:
        credentials: HTTP Authorization credentials from request.

    Returns:
        The validated token if security is enabled and valid.

    Raises:
        AuthenticationError: If authentication fails.
    """
    # Skip authentication if disabled
    if not settings.A2A_SECURITY_ENABLED:
        return None

    # Check if credentials provided
    if not credentials:
        raise AuthenticationError("Missing authentication token")

    token = credentials.credentials

    # Validate against static bearer token if configured
    if settings.A2A_BEARER_TOKEN:
        if token != settings.A2A_BEARER_TOKEN:
            logger.warning("Invalid bearer token provided")
            raise AuthenticationError("Invalid authentication token")
        return token

    # Validate JWT if configured
    if settings.A2A_JWT_SECRET:
        try:
            import jwt

            jwt.decode(
                token,
                settings.A2A_JWT_SECRET,
                algorithms=[settings.A2A_JWT_ALGORITHM],
            )
            return token
        except jwt.ExpiredSignatureError as e:
            raise AuthenticationError("Token has expired") from e
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid JWT token: {e}")
            raise AuthenticationError("Invalid authentication token") from e

    # If no token validation configured but security is enabled,
    # just verify that a token was provided
    return token


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str | None:
    """
    Optional authentication - returns None if not authenticated.

    Useful for endpoints that work both authenticated and anonymously.

    Args:
        credentials: HTTP Authorization credentials from request.

    Returns:
        The validated token if provided and valid, None otherwise.
    """
    if not credentials:
        return None

    try:
        return await verify_bearer_token(credentials)
    except HTTPException:
        return None


def require_scope(required_scope: str):
    """
    Dependency factory for scope-based authorization.

    Args:
        required_scope: The required scope string.

    Returns:
        A dependency function that validates the scope.
    """

    async def scope_validator(
        token: str = Depends(verify_bearer_token),
    ) -> str:
        """Validate that the token has the required scope."""
        if not settings.A2A_JWT_SECRET:
            # No JWT validation, scopes not available
            return token

        try:
            import jwt

            payload = jwt.decode(
                token,
                settings.A2A_JWT_SECRET,
                algorithms=[settings.A2A_JWT_ALGORITHM],
            )
            scopes = payload.get("scope", "").split()
            if required_scope not in scopes:
                raise AuthorizationError(f"Missing required scope: {required_scope}")
            return token
        except jwt.InvalidTokenError as e:
            raise AuthenticationError("Invalid token") from e

    return scope_validator
