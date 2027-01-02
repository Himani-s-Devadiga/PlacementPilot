
from uuid import UUID

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.dependencies import require_role
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.student_profile import ResumeATSAnalysisResponse

from app.services.resume_ats_service import analyse_resume
from app.schemas.student_profile import (
    StudentAcademicResponse,
    StudentAcademicUpdate,
    StudentCareerResponse,
    StudentCareerUpdate,
    StudentPersonalResponse,
    StudentPersonalUpdate,
    StudentProfileResponse,
    StudentResumeResponse,
    StudentSkillsUpdate,
    StudentSkillResponse,
)
from app.services.student_profile_service import (
    calculate_profile_completion,
    get_preferred_roles,
    get_student_resumes,
    get_student_skills,
    update_academic_profile,
    update_career_preferences,
    update_personal_profile,
    update_student_skills,
)
from app.services.student_resume_service import (
    delete_student_resume,
    get_resume_file_path,
    get_student_resume_by_id,
    set_primary_resume,
    upload_student_resume,
)

from app.schemas.student_profile import ResumeExtractionResponse

from app.services.resume_extraction_service import (
    extract_resume_suggestions,
    extract_resume_text,
)

router = APIRouter(
    prefix="/api/profile",
    tags=["Student Profile"],
)


# --------------------------------------------------
# Get complete student profile
# --------------------------------------------------

@router.get("", response_model=StudentProfileResponse)
def get_student_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    from app.models.student_profile import (
        StudentAcademic,
        StudentCareerPreference,
        StudentProfile,
    )

    personal = (
        db.query(StudentProfile)
        .filter(StudentProfile.user_id == current_user.id)
        .first()
    )

    academic = (
        db.query(StudentAcademic)
        .filter(StudentAcademic.user_id == current_user.id)
        .first()
    )

    career = (
        db.query(StudentCareerPreference)
        .filter(StudentCareerPreference.user_id == current_user.id)
        .first()
    )

    skills = get_student_skills(db, current_user.id)
    resumes = get_student_resumes(db, current_user.id)

    career_data = None

    if career is not None:
        career_data = {
            "career_objective": career.career_objective,
            "preferred_work_mode": career.preferred_work_mode,
            "willing_to_relocate": career.willing_to_relocate,
            "preferred_roles": get_preferred_roles(
                db,
                current_user.id,
            ),
        }

    completion = calculate_profile_completion(
        db,
        current_user,
    )

    return {
        "account": current_user,
        "personal": personal,
        "academic": academic,
        "skills": skills,
        "career": career_data,
        "resumes": resumes,
        **completion,
    }


# --------------------------------------------------
# Update personal information
# --------------------------------------------------

@router.patch(
    "/personal",
    response_model=StudentPersonalResponse,
)
def update_personal_information(
    payload: StudentPersonalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return update_personal_profile(
        db,
        current_user.id,
        payload,
    )


# --------------------------------------------------
# Update academic information
# --------------------------------------------------

@router.patch(
    "/academic",
    response_model=StudentAcademicResponse,
)
def update_academic_information(
    payload: StudentAcademicUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return update_academic_profile(
        db,
        current_user.id,
        payload,
    )


# --------------------------------------------------
# Replace student skills
# --------------------------------------------------

@router.put(
    "/skills",
    response_model=list[StudentSkillResponse],
)
def replace_student_skills(
    payload: StudentSkillsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return update_student_skills(
        db,
        current_user.id,
        payload,
    )


# --------------------------------------------------
# Update career preferences
# --------------------------------------------------

@router.put(
    "/career",
    response_model=StudentCareerResponse,
)
def update_student_career(
    payload: StudentCareerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    career = update_career_preferences(
        db,
        current_user.id,
        payload,
    )

    return {
        "career_objective": career.career_objective,
        "preferred_work_mode": career.preferred_work_mode,
        "willing_to_relocate": career.willing_to_relocate,
        "preferred_roles": get_preferred_roles(
            db,
            current_user.id,
        ),
    }


# --------------------------------------------------
# List student resumes
# --------------------------------------------------

@router.get(
    "/resumes",
    response_model=list[StudentResumeResponse],
)
def list_student_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return get_student_resumes(
        db,
        current_user.id,
    )


# --------------------------------------------------
# Download student resume
# --------------------------------------------------

@router.get(
    "/resumes/{resume_id}/download",
    response_class=FileResponse,
)
def download_student_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    resume = get_student_resume_by_id(
        db,
        current_user.id,
        resume_id,
    )

    if resume is None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    file_path = get_resume_file_path(
        db,
        current_user.id,
        resume_id,
    )

    return FileResponse(
        path=file_path,
        media_type=resume.mime_type,
        filename=resume.original_filename,
    )


# --------------------------------------------------
# Upload student resume
# --------------------------------------------------

@router.post(
    "/resumes",
    response_model=StudentResumeResponse,
    status_code=201,
)
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return await upload_student_resume(
        db,
        current_user.id,
        file,
    )
@router.patch(
    "/resumes/{resume_id}/primary",
    response_model=StudentResumeResponse,
)
def make_primary_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return set_primary_resume(
        db=db,
        user_id=current_user.id,
        resume_id=resume_id,
    )
# --------------------------------------------------
# Delete student resume
# --------------------------------------------------

@router.delete(
    "/resumes/{resume_id}",
)
def remove_student_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    return delete_student_resume(
        db=db,
        user_id=current_user.id,
        resume_id=resume_id,
    )

# --------------------------------------------------
# Extract information from student resume
# --------------------------------------------------

@router.post(
    "/resumes/{resume_id}/extract",
    response_model=ResumeExtractionResponse,
)
def extract_student_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    resume = get_student_resume_by_id(
        db,
        current_user.id,
        resume_id,
    )

    if resume is None:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    file_path = get_resume_file_path(
        db,
        current_user.id,
        resume_id,
    )

    extracted_text = extract_resume_text(file_path)

    return extract_resume_suggestions(extracted_text)

# --------------------------------------------------
# ATS Resume Analysis
# --------------------------------------------------

@router.post(
    "/resumes/{resume_id}/ats-analysis",
    response_model=ResumeATSAnalysisResponse,
)
def analyse_student_resume(
    resume_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("student")),
):
    resume = get_student_resume_by_id(
        db,
        current_user.id,
        resume_id,
    )

    if resume is None:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    file_path = get_resume_file_path(
        db,
        current_user.id,
        resume_id,
    )

    extracted_text = extract_resume_text(file_path)

    return analyse_resume(extracted_text)