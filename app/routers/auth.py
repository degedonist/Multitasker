from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.refresh_token import RefreshToken
from app.schemas.auth import LoginRequest, LoginResponse, RefreshRequest, RegisterRequest, TokenData
from app.services import auth_service as auth_svc
from app.services.auth_service import create_access_token, create_refresh_token

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    try:
        user = await auth_svc.register_user(
            db, body.username, body.email, body.password, body.full_name
        )
        return {"id": str(user.id), "username": user.username, "email": user.email}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from e


@router.post("/login")
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    try:
        user = await auth_svc.authenticate_user(db, body.email, body.password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e

    access_token, _ = create_access_token(str(user.id))
    refresh_token, jti = create_refresh_token(str(user.id))

    import hashlib
    from datetime import datetime, timedelta

    token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    await auth_svc.save_refresh_token(db, user.id, token_hash, expires_at)

    return LoginResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh")
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    import hashlib
    from datetime import datetime

    token_hash = hashlib.sha256(body.refresh_token.encode()).hexdigest()
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.revoked == False,
            RefreshToken.expires_at > datetime.now(UTC),
        )
    )
    rt = result.scalar_one_or_none()
    if not rt:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")

    try:
        payload = jwt.decode(body.refresh_token, settings.secret_key, algorithms=[settings.algorithm])
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from None

    rt.revoked = True
    await db.commit()

    new_access, _ = create_access_token(user_id)
    new_refresh, new_jti = create_refresh_token(user_id)
    new_hash = hashlib.sha256(new_refresh.encode()).hexdigest()
    from datetime import timedelta
    expires_at = datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days)
    await auth_svc.save_refresh_token(db, rt.user_id, new_hash, expires_at)

    return LoginResponse(access_token=new_access, refresh_token=new_refresh)


@router.post("/logout")
async def logout(token: TokenData = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    await auth_svc.blacklist_access_token(token.jti)
    await auth_svc.revoke_all_user_tokens(db, token.user_id)
    return {"message": "Logged out"}
