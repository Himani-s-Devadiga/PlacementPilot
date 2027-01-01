
import mimetypes
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import require_role
from app.db.dependencies import get_db
from app.models.user import User
from app.models.student_profile import (
    StudentAcademic,
    StudentCareerPreference,
    StudentProfile,
    StudentResume,
)
from app.schemas.admin import AdminUserResponse, UserStatusUpdate
from app.schemas.student_profile import StudentProfileResponse
from app.services.student_profile_service import (
    calculate_profile_completion,
    get_preferred_roles,
    get_student_resumes,
    get_student_skills,
)
from app.services.student_resume_service import get_resume_file_path


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


# --------------------------------------------------
# Get all users
# --------------------------------------------------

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


# --------------------------------------------------
# Update user active status
# --------------------------------------------------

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


# --------------------------------------------------
# View a student's complete profile (read-only)
# --------------------------------------------------

@router.get(
    "/students/{user_id}/profile",
    response_model=StudentProfileResponse,
)
def get_student_profile_for_admin(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role("admin")),
):
    student = (
        db.query(User)
        .filter(
            User.id == user_id,
            User.role == "student",
        )
        .first()
    )

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    personal = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == student.id)
        .first()
    )

    academic = (
        db.query(StudentAcademic)
        .filter(StudentAcademic.user_id == student.id)
        .first()
    )

    career = (
        db.query(StudentCareerPreference)
        .filter(StudentCareerPreference.user_id == student.id)
        .first()
    )

    skills = get_student_skills(db, student.id)
    resumes = get_student_resumes(db, student.id)

    career_data = None

    if career is not None:
        career_data = {
            "career_objective": career.career_objective,
            "preferred_work_mode": career.preferred_work_mode,
            "willing_to_relocate": career.willing_to_relocate,
            "preferred_roles": get_preferred_roles(db, student.id),
        }

    completion = calculate_profile_completion(db, student)

    return {
        "account": student,
        "personal": personal,
        "academic": academic,
        "skills": skills,
        "career": career_data,
        "resumes": resumes,
        **completion,
    }


# --------------------------------------------------
# Download a student's resume (read-only)
# --------------------------------------------------

@router.get(
    "/students/{user_id}/resumes/{resume_id}/download",
)
def download_student_resume_for_admin(
    user_id: UUID,
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role("admin")),
):
    student = (
        db.query(User)
        .filter(
            User.id == user_id,
            User.role == "student",
        )
        .first()
    )

    if student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    file_path = get_resume_file_path(
        db=db,
        user_id=student.id,
        resume_id=resume_id,
    )

    resume = (
        db.query(StudentResume)
        .filter(
            StudentResume.id == resume_id,
            StudentResume.user_id == student.id,
        )
        .first()
    )

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    return FileResponse(
        path=file_path,
        filename=resume.original_filename,
        media_type=(
            mimetypes.guess_type(resume.original_filename)[0]
            or "application/octet-stream"
        ),
    )
# --------------------------------------------------
# Get platform statistics
# --------------------------------------------------

@router.get("/statistics")
def get_admin_statistics(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_role("admin")),
):
    total_users = db.query(User).count()

    total_students = (
        db.query(User)
        .filter(User.role == "student")
        .count()
    )

    total_admins = (
        db.query(User)
        .filter(User.role == "admin")
        .count()
    )

    active_users = (
        db.query(User)
        .filter(User.is_active.is_(True))
        .count()
    )

    return {
        "total_users": total_users,
        "total_students": total_students,
        "total_admins": total_admins,
        "active_users": active_users,
    }