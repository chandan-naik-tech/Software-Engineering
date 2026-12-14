"""Admin-only authentication routes: rate-limited login and profile check."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.db.database import get_db
from backend.db.models import User
from backend.schemas.schemas import TokenOut, UserLogin, UserOut
from backend.services.auth_service import (
    check_login_rate_limit,
    create_access_token,
    get_client_ip,
    require_admin,
    reset_rate_limit,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Admin Authentication"])


@router.post("/login", response_model=TokenOut)
def admin_login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    client_ip = get_client_ip(request)
    rate_key = f"{client_ip}:{email}"
    check_login_rate_limit(rate_key)

    user = db.query(User).filter(User.email == email, User.role == "admin").first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin email or password.")

    reset_rate_limit(rate_key)
    token = create_access_token(user)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_admin_me(admin: User = Depends(require_admin)):
    return admin
