# Microservice Module: auth.py
import os
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.db.database import get_db
from app.db.models_user import Role, User, UserRole


router = APIRouter(prefix="/auth", tags=["Authentication"])
admin_router = APIRouter(prefix="/admin/users", tags=["Admin - Users"])

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ---------- Request and response schemas ----------

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=150)


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=150)
    avatar_url: str | None = None


class AdminUserUpdateRequest(ProfileUpdateRequest):
    is_active: bool | None = None
    is_verified: bool | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Helpers ----------

def user_payload(user: User) -> dict:
    """Return public user fields only; never return password_hash."""
    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "avatar_url": user.avatar_url,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
        "roles": [role.code for role in user.roles],
    }


def ensure_default_roles(db: Session) -> tuple[Role, Role]:
    customer_role = db.scalar(
        select(Role).where(Role.code == "customer")
    )
    admin_role = db.scalar(
        select(Role).where(Role.code == "admin")
    )

    if customer_role is None:
        customer_role = Role(
            code="customer",
            name="Customer",
            description="Standard customer account",
        )
        db.add(customer_role)

    if admin_role is None:
        admin_role = Role(
            code="admin",
            name="Administrator",
            description="Can manage customer accounts",
        )
        db.add(admin_role)

    db.flush()
    return customer_role, admin_role


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Session = Depends(get_db),
) -> User:
    payload = decode_access_token(token)

    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.get(User, payload["sub"])

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if not any(role.code == "admin" for role in current_user.roles):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permission required",
        )

    return current_user


# ---------- Customer authentication ----------

@router.post(
    "/register",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
)
def register(
    body: RegisterRequest,
    db: Session = Depends(get_db),
):
    email = str(body.email).lower().strip()

    existing_user = db.scalar(
        select(User).where(User.email == email)
    )
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email is already registered",
        )

    try:
        customer_role, _ = ensure_default_roles(db)

        user = User(
            email=email,
            password_hash=hash_password(body.password),
            display_name=body.display_name.strip(),
        )
        db.add(user)
        db.flush()

        db.add(
            UserRole(
                user_id=user.id,
                role_id=customer_role.id,
            )
        )

        db.commit()
        db.refresh(user)
        return user_payload(user)

    except Exception:
        db.rollback()
        raise


@router.post("/login", response_model=TokenResponse)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Session = Depends(get_db),
):
    # OAuth2PasswordRequestForm uses "username" for the email field.
    email = form.username.lower().strip()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if user is None or not verify_password(
        form.password, user.password_hash
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is inactive",
        )

    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me")
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return user_payload(current_user)


@router.patch("/me")
def update_my_profile(
    body: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Customers can only change their own profile fields.
    data = body.model_dump(exclude_unset=True)

    for field, value in data.items():
        setattr(current_user, field, value)

    db.commit()
    db.refresh(current_user)

    return user_payload(current_user)


# ---------- Admin: customer management ----------

@admin_router.get("")
def list_users(
    q: str | None = None,
    active: bool | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    stmt = select(User).order_by(User.created_at.desc())

    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                User.email.ilike(pattern),
                User.display_name.ilike(pattern),
            )
        )

    if active is not None:
        stmt = stmt.where(User.is_active == active)

    users = db.scalars(
        stmt.offset(offset).limit(limit)
    ).unique().all()

    return {
        "items": [user_payload(user) for user in users],
        "offset": offset,
        "limit": limit,
    }


@admin_router.get("/{user_id}")
def get_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    return user_payload(user)


@admin_router.patch("/{user_id}")
def admin_update_user(
    user_id: str,
    body: AdminUserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    data = body.model_dump(exclude_unset=True)

    if user.id == admin.id and data.get("is_active") is False:
        raise HTTPException(
            status_code=400,
            detail="Admin cannot deactivate their own account",
        )

    for field, value in data.items():
        setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return user_payload(user)


@admin_router.post("/{user_id}/deactivate")
def deactivate_user(
    user_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    if user.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="Admin cannot deactivate their own account",
        )

    user.is_active = False
    db.commit()

    return {"message": "User deactivated", "user_id": user.id}


@admin_router.post("/{user_id}/activate")
def activate_user(
    user_id: str,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user.is_active = True
    db.commit()

    return {"message": "User activated", "user_id": user.id}


# ---------- Initial admin setup ----------

def bootstrap_admin(db: Session) -> None:
    """Create the first admin if credentials are configured."""
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")

    if not email or not password:
        return

    existing = db.scalar(
        select(User).where(User.email == email)
    )
    if existing:
        return

    _, admin_role = ensure_default_roles(db)

    admin_user = User(
        email=email,
        password_hash=hash_password(password),
        display_name=os.getenv(
            "BOOTSTRAP_ADMIN_NAME", "Wildnote Admin"
        ),
        is_active=True,
        is_verified=True,
    )
    db.add(admin_user)
    db.flush()

    db.add(
        UserRole(
            user_id=admin_user.id,
            role_id=admin_role.id,
        )
    )
    db.commit()
