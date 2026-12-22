
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.dependencies import require_role
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.admin import AdminUserResponse, UserStatusUpdate


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


@router.get("/users", response_model=list[AdminUserResponse])
def get_all_users(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role("admin")),
):
    users = (
        db.query(User)
        .order_by(User.created_at.desc())
        .all()
    )

    return users


@router.patch("/users/{user_id}/status", response_model=AdminUserResponse)
def update_user_status(
    user_id: UUID,
    status_data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role("admin")),
):
    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if user.id == current_admin.id and not status_data.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own account.",
        )

    user.is_active = status_data.is_active

    db.commit()
    db.refresh(user)

    return user
