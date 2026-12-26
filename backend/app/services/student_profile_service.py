
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.student_profile import (
    Skill,
    StudentAcademic,
    StudentCareerPreference,
    StudentPreferredRole,
    StudentProfile,
    StudentResume,
    StudentSkill,
)
from app.models.user import User
from app.schemas.student_profile import (
    StudentAcademicUpdate,
    StudentCareerUpdate,
    StudentPersonalUpdate,
    StudentSkillsUpdate,
)


# --------------------------------------------------
# Profile creation helpers
# These helpers do not commit independently.
# The calling operation owns the transaction.
# --------------------------------------------------

def get_or_create_profile(db: Session, user_id: uuid.UUID):
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == user_id)
        .first()
    )

    if profile is None:
        profile = StudentProfile(user_id=user_id)
        db.add(profile)
        db.flush()

    return profile


def get_or_create_academic(db: Session, user_id: uuid.UUID):
    academic = (
        db.query(StudentAcademic)
        .filter(StudentAcademic.user_id == user_id)
        .first()
    )

    if academic is None:
        academic = StudentAcademic(user_id=user_id)
        db.add(academic)
        db.flush()

    return academic


def get_or_create_career(db: Session, user_id: uuid.UUID):
    career = (
        db.query(StudentCareerPreference)
        .filter(StudentCareerPreference.user_id == user_id)
        .first()
    )

    if career is None:
        career = StudentCareerPreference(user_id=user_id)
        db.add(career)
        db.flush()

    return career


# --------------------------------------------------
# Personal information
# --------------------------------------------------

def update_personal_profile(
    db: Session,
    user_id: uuid.UUID,
    payload: StudentPersonalUpdate,
):
    try:
        profile = get_or_create_profile(db, user_id)

        updates = payload.model_dump(exclude_unset=True)

        for field, value in updates.items():
            if field.endswith("_url") and value is not None:
                value = str(value)

            setattr(profile, field, value)

        db.commit()
        db.refresh(profile)

        return profile

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# Academic information
# --------------------------------------------------

def update_academic_profile(
    db: Session,
    user_id: uuid.UUID,
    payload: StudentAcademicUpdate,
):
    try:
        academic = get_or_create_academic(db, user_id)

        updates = payload.model_dump(exclude_unset=True)

        for field, value in updates.items():
            setattr(academic, field, value)

        db.commit()
        db.refresh(academic)

        return academic

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# Skills
# --------------------------------------------------

def get_student_skills(db: Session, user_id: uuid.UUID):
    results = (
        db.query(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .filter(StudentSkill.user_id == user_id)
        .order_by(Skill.name)
        .all()
    )

    return [
        {
            "id": skill.id,
            "name": skill.name,
            "category": skill.category,
            "proficiency": association.proficiency,
        }
        for association, skill in results
    ]


def update_student_skills(
    db: Session,
    user_id: uuid.UUID,
    payload: StudentSkillsUpdate,
):
    normalized_skills = []
    seen_names = set()

    for item in payload.skills:
        name = item.name.strip()
        normalized_name = name.lower()

        if normalized_name in seen_names:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Duplicate skill in request: {name}",
            )

        seen_names.add(normalized_name)

        if item.category == "technical" and item.proficiency is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Technical skill '{name}' requires proficiency.",
            )

        if item.category == "soft" and item.proficiency is not None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Soft skill '{name}' must not have proficiency.",
            )

        normalized_skills.append(
            (name, item.category, item.proficiency)
        )

    try:
        existing = (
            db.query(StudentSkill)
            .filter(StudentSkill.user_id == user_id)
            .all()
        )

        for association in existing:
            db.delete(association)

        # Flush deletions before inserting replacement associations.
        # This prevents duplicate-key violations when saving existing skills.
        db.flush()

        for name, category, proficiency in normalized_skills:
            skill = (
                db.query(Skill)
                .filter(
                    func.lower(func.btrim(Skill.name)) == name.lower()
                )
                .first()
            )

            if skill is None:
                skill = Skill(
                    name=name,
                    category=category,
                )
                db.add(skill)
                db.flush()

            elif skill.category != category:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Skill '{name}' already exists "
                        "under a different category."
                    ),
                )

            db.add(
                StudentSkill(
                    user_id=user_id,
                    skill_id=skill.id,
                    proficiency=proficiency,
                )
            )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_student_skills(db, user_id)


# --------------------------------------------------
# Career preferences
# --------------------------------------------------

def get_preferred_roles(db: Session, user_id: uuid.UUID):
    roles = (
        db.query(StudentPreferredRole)
        .filter(StudentPreferredRole.user_id == user_id)
        .order_by(StudentPreferredRole.created_at)
        .all()
    )

    return [item.role_title for item in roles]


def update_career_preferences(
    db: Session,
    user_id: uuid.UUID,
    payload: StudentCareerUpdate,
):
    try:
        career = get_or_create_career(db, user_id)

        updates = payload.model_dump(exclude_unset=True)
        preferred_roles = updates.pop("preferred_roles", None)

        for field, value in updates.items():
            setattr(career, field, value)

        if preferred_roles is not None:
            normalized_roles = []
            seen_roles = set()

            for role in preferred_roles:
                cleaned_role = role.strip()
                normalized = cleaned_role.lower()

                if not 2 <= len(cleaned_role) <= 80:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=(
                            "Preferred role titles must contain "
                            "2 to 80 characters."
                        ),
                    )

                if normalized in seen_roles:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Duplicate preferred role: {cleaned_role}",
                    )

                seen_roles.add(normalized)
                normalized_roles.append(cleaned_role)

            (
                db.query(StudentPreferredRole)
                .filter(StudentPreferredRole.user_id == user_id)
                .delete(synchronize_session=False)
            )

            for role_title in normalized_roles:
                db.add(
                    StudentPreferredRole(
                        user_id=user_id,
                        role_title=role_title,
                    )
                )

        db.commit()
        db.refresh(career)

        return career

    except Exception:
        db.rollback()
        raise


# --------------------------------------------------
# Resume metadata
# --------------------------------------------------

def get_student_resumes(db: Session, user_id: uuid.UUID):
    return (
        db.query(StudentResume)
        .filter(StudentResume.user_id == user_id)
        .order_by(StudentResume.uploaded_at.desc())
        .all()
    )


# --------------------------------------------------
# Profile completion
# --------------------------------------------------

def calculate_profile_completion(
    db: Session,
    user: User,
) -> dict:
    profile = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == user.id)
        .first()
    )

    academic = (
        db.query(StudentAcademic)
        .filter(StudentAcademic.user_id == user.id)
        .first()
    )

    career = (
        db.query(StudentCareerPreference)
        .filter(StudentCareerPreference.user_id == user.id)
        .first()
    )

    skills = get_student_skills(db, user.id)

    has_preferred_role = (
        db.query(StudentPreferredRole)
        .filter(StudentPreferredRole.user_id == user.id)
        .first()
        is not None
    )

    has_primary_resume = (
        db.query(StudentResume)
        .filter(
            StudentResume.user_id == user.id,
            StudentResume.is_primary.is_(True),
        )
        .first()
        is not None
    )

    sections = {
        "personal": bool(
            profile
            and profile.phone
            and profile.summary
        ),
        "academic": bool(
            academic
            and academic.college_name
            and academic.degree
            and academic.branch
            and academic.cgpa is not None
        ),
        "skills": (
            any(item["category"] == "technical" for item in skills)
            and any(item["category"] == "soft" for item in skills)
        ),
        "career": bool(
            career
            and career.career_objective
            and has_preferred_role
        ),
        "resume": has_primary_resume,
    }

    return {
        "completion_percentage": sum(sections.values()) * 20,
        "sections": sections,
    }
