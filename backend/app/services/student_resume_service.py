
import io
import uuid
import zipfile
from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.student_profile import StudentResume
from app.models.user import User


ALLOWED_EXTENSIONS = {
    ".pdf": "application/pdf",
    ".doc": "application/msword",
    ".docx": (
        "application/vnd.openxmlformats-officedocument."
        "wordprocessingml.document"
    ),
}

CHUNK_SIZE = 64 * 1024


def validate_resume_content(data: bytes, extension: str) -> bool:
    """Validate file content using its actual format signature."""

    if extension == ".pdf":
        return data.startswith(b"%PDF-")

    if extension == ".doc":
        # Legacy Microsoft Word OLE Compound File signature.
        return data.startswith(
            bytes.fromhex("D0 CF 11 E0 A1 B1 1A E1")
        )

    if extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = set(archive.namelist())

                if (
                    "[Content_Types].xml" not in names
                    or "word/document.xml" not in names
                ):
                    return False

                content_types = archive.read(
                    "[Content_Types].xml"
                )

                return (
                    b"wordprocessingml.document.main+xml"
                    in content_types
                )

        except (zipfile.BadZipFile, KeyError, OSError):
            return False

    return False


def get_student_resume_by_id(
    db: Session,
    user_id: uuid.UUID,
    resume_id: uuid.UUID,
):
    return (
        db.query(StudentResume)
        .filter(
            StudentResume.id == resume_id,
            StudentResume.user_id == user_id,
        )
        .first()
    )


async def upload_student_resume(
    db: Session,
    user_id: uuid.UUID,
    upload: UploadFile,
):
    original_filename = upload.filename or ""
    safe_filename = original_filename.replace("\\", "/").split("/")[-1]
    safe_filename = safe_filename.strip()

    if (
        not safe_filename
        or len(safe_filename) > 255
        or any(ord(char) < 32 for char in safe_filename)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid resume filename.",
        )

    extension = Path(safe_filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOC, and DOCX files are allowed.",
        )

    # Read in chunks and enforce the size limit.
    file_chunks = []
    total_size = 0

    while True:
        chunk = await upload.read(CHUNK_SIZE)

        if not chunk:
            break

        total_size += len(chunk)

        if total_size > settings.RESUME_MAX_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Resume file must not exceed 5 MB.",
            )

        file_chunks.append(chunk)

    file_data = b"".join(file_chunks)

    if not file_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded resume is empty.",
        )

    if not validate_resume_content(file_data, extension):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content does not match the selected file type.",
        )

    # Lock the student's user row to prevent concurrent uploads
    # from exceeding the resume count.
    stored_path = None

    try:
        db.query(User).filter(User.id == user_id).with_for_update().first()

        existing_count = (
            db.query(StudentResume)
            .filter(StudentResume.user_id == user_id)
            .count()
        )

        if existing_count >= settings.RESUME_MAX_COUNT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You can upload a maximum of 3 resumes.",
            )

        is_first_resume = existing_count == 0

        storage_dir = Path(settings.RESUME_STORAGE_DIR)
        storage_dir.mkdir(parents=True, exist_ok=True)

        stored_name = f"{uuid.uuid4().hex}{extension}"
        stored_path = storage_dir / stored_name

        stored_path.write_bytes(file_data)

        resume = StudentResume(
            user_id=user_id,
            original_filename=safe_filename,
            stored_name=stored_name,
            mime_type=ALLOWED_EXTENSIONS[extension],
            size_bytes=total_size,
            is_primary=is_first_resume,
        )

        db.add(resume)
        db.commit()
        db.refresh(resume)

        return resume

    except Exception:
        db.rollback()

        if stored_path is not None:
            stored_path.unlink(missing_ok=True)

        raise

    finally:
        await upload.close()


def get_student_resumes(db: Session, user_id: uuid.UUID):
    return (
        db.query(StudentResume)
        .filter(StudentResume.user_id == user_id)
        .order_by(StudentResume.uploaded_at.desc())
        .all()
    )


def get_resume_file_path(
    db: Session,
    user_id: uuid.UUID,
    resume_id: uuid.UUID,
) -> Path:
    resume = get_student_resume_by_id(db, user_id, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    storage_dir = Path(settings.RESUME_STORAGE_DIR).resolve()
    file_path = (storage_dir / resume.stored_name).resolve()

    if file_path.parent != storage_dir or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file not found.",
        )

    return file_path


def set_primary_resume(
    db: Session,
    user_id: uuid.UUID,
    resume_id: uuid.UUID,
):
    resume = get_student_resume_by_id(db, user_id, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    try:
        (
            db.query(StudentResume)
            .filter(StudentResume.user_id == user_id)
            .update(
                {StudentResume.is_primary: False},
                synchronize_session=False,
            )
        )

        resume.is_primary = True
        db.commit()
        db.refresh(resume)

        return resume

    except Exception:
        db.rollback()
        raise


def delete_student_resume(
    db: Session,
    user_id: uuid.UUID,
    resume_id: uuid.UUID,
):
    resume = get_student_resume_by_id(db, user_id, resume_id)

    if resume is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found.",
        )

    stored_path = Path(settings.RESUME_STORAGE_DIR) / resume.stored_name

    try:
        was_primary = resume.is_primary

        remaining_resumes = (
            db.query(StudentResume)
            .filter(
                StudentResume.user_id == user_id,
                StudentResume.id != resume_id,
            )
            .order_by(
                StudentResume.uploaded_at.desc(),
                StudentResume.id.desc(),
            )
            .all()
        )

        another_primary_exists = any(
            item.is_primary for item in remaining_resumes
        )

        needs_replacement = (
            was_primary or not another_primary_exists
        )

        if needs_replacement and remaining_resumes:
            (
                db.query(StudentResume)
                .filter(StudentResume.user_id == user_id)
                .update(
                    {StudentResume.is_primary: False},
                    synchronize_session=False,
                )
            )
            db.flush()

        db.delete(resume)
        db.flush()

        if needs_replacement and remaining_resumes:
            remaining_resumes[0].is_primary = True

        db.commit()

    except Exception:
        db.rollback()
        raise

    stored_path.unlink(missing_ok=True)

    return {"message": "Resume deleted successfully."}
