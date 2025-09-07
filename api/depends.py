from typing import Any

from fastapi import HTTPException, Request

from tools.ftt_tools import FTTTools


async def verify_auth(request: Request) -> dict[str, Any]:
    """FastAPI dependency to verify Authorization header via FTTAPIClient.

    Uses FTTAPIClient.verify_token to verify the authentication token.
    """
    auth_header = request.headers.get("authorization")
    if not auth_header:
        raise HTTPException(status_code=401,
                            detail="Missing Authorization header")

    # Extract token from header: support "Bearer <token>" or raw token
    parts = auth_header.split()
    token = parts[-1] if parts else auth_header
    if not token:
        raise HTTPException(status_code=401,
                            detail="Invalid Authorization header")

    try:
        # Use FTTTools to verify the token
        verification_result = await FTTTools.verify_token(token)

        # Extract user information from the verification result
        if verification_result.get("valid"):
            payload = verification_result.get("user_info", {})
            user_id = None

            if isinstance(payload, dict):
                data_field = payload.get("data") if isinstance(
                    payload.get("data"), dict) else None
                user_id = (payload.get("id") or payload.get("user_id")
                           or (data_field.get("id") if data_field else None) or
                           (data_field.get("user_id") if data_field else None))

            request.state.user = payload
            request.state.user_id = user_id
            return {"user": payload, "user_id": user_id}
        else:
            raise HTTPException(status_code=401,
                                detail=verification_result.get(
                                    "error", "Token verification failed"))

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401,
                            detail=f"Token verification failed: {str(e)}")
