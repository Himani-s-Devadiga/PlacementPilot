import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    phone = Column(String(20), nullable=True)

    date_of_birth = Column(Date, nullable=True)

    gender = Column(String(20), nullable=True)

    city = Column(String(100), nullable=True)

    state = Column(String(100), nullable=True)

    linkedin_url = Column(String(500), nullable=True)

    github_url = Column(String(500), nullable=True)

    portfolio_url = Column(String(500), nullable=True)

    summary = Column(String(1000), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "gender IS NULL OR gender IN "
            "('female', 'male', 'other', 'prefer_not_to_say')",
            name="check_student_profile_gender",
        ),
    )


class StudentAcademic(Base):
    __tablename__ = "student_academics"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    college_name = Column(String(150), nullable=True)

    degree = Column(String(150), nullable=True)

    branch = Column(String(150), nullable=True)

    current_semester = Column(Integer, nullable=True)

    cgpa = Column(Numeric(4, 2), nullable=True)

    graduation_year = Column(Integer, nullable=True)

    tenth_percentage = Column(Numeric(5, 2), nullable=True)

    twelfth_percentage = Column(Numeric(5, 2), nullable=True)

    active_backlogs = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "current_semester IS NULL OR "
            "(current_semester BETWEEN 1 AND 8)",
            name="check_student_academic_semester",
        ),
        CheckConstraint(
            "cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10)",
            name="check_student_academic_cgpa",
        ),
        CheckConstraint(
            "graduation_year IS NULL OR "
            "(graduation_year BETWEEN 1990 AND 2100)",
            name="check_student_academic_graduation_year",
        ),
        CheckConstraint(
            "tenth_percentage IS NULL OR "
            "(tenth_percentage >= 0 AND tenth_percentage <= 100)",
            name="check_student_academic_tenth_percentage",
        ),
        CheckConstraint(
            "twelfth_percentage IS NULL OR "
            "(twelfth_percentage >= 0 AND twelfth_percentage <= 100)",
            name="check_student_academic_twelfth_percentage",
        ),
        CheckConstraint(
            "active_backlogs IS NULL OR "
            "(active_backlogs BETWEEN 0 AND 20)",
            name="check_student_academic_backlogs",
        ),
    )


class Skill(Base):
    __tablename__ = "skills"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name = Column(String(50), nullable=False)

    category = Column(String(20), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    student_skills = relationship(
        "StudentSkill",
        back_populates="skill",
    )

    __table_args__ = (
        CheckConstraint(
            "category IN ('technical', 'soft')",
            name="check_skill_category",
        ),
        CheckConstraint(
            "char_length(btrim(name)) BETWEEN 2 AND 50",
            name="check_skill_name_length",
        ),
        Index(
            "uq_skills_name_lower",
            func.lower(func.btrim(name)),
            unique=True,
        ),
    )


class StudentSkill(Base):
    __tablename__ = "student_skills"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    skill_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("skills.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    proficiency = Column(String(20), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User")

    skill = relationship(
        "Skill",
        back_populates="student_skills",
    )

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "skill_id",
            name="uq_student_skills_user_skill",
        ),
        CheckConstraint(
            "proficiency IS NULL OR proficiency IN "
            "('beginner', 'intermediate', 'advanced')",
            name="check_student_skill_proficiency",
        ),
    )


class StudentCareerPreference(Base):
    __tablename__ = "student_career_preferences"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    career_objective = Column(String(1000), nullable=True)

    preferred_work_mode = Column(String(20), nullable=True)

    willing_to_relocate = Column(Boolean, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User")

    preferred_roles = relationship(
        "StudentPreferredRole",
        primaryjoin="StudentCareerPreference.user_id == foreign(StudentPreferredRole.user_id)",
        viewonly=True,
    )

    __table_args__ = (
        CheckConstraint(
            "preferred_work_mode IS NULL OR preferred_work_mode IN "
            "('onsite', 'remote', 'hybrid')",
            name="check_student_career_work_mode",
        ),
    )


class StudentPreferredRole(Base):
    __tablename__ = "student_preferred_roles"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    role_title = Column(String(80), nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user = relationship("User")

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "role_title",
            name="uq_student_preferred_roles_user_title",
        ),
        CheckConstraint(
            "char_length(btrim(role_title)) BETWEEN 2 AND 80",
            name="check_preferred_role_title_length",
        ),
    )


class StudentResume(Base):
    __tablename__ = "student_resumes"

    id = Column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    original_filename = Column(String(255), nullable=False)

    stored_name = Column(
        String(255),
        unique=True,
        nullable=False,
    )

    mime_type = Column(String(127), nullable=False)

    size_bytes = Column(Integer, nullable=False)

    is_primary = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    uploaded_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    user = relationship("User")

    __table_args__ = (
        CheckConstraint(
            "size_bytes > 0",
            name="check_student_resume_size",
        ),
        Index(
            "uq_student_resumes_one_primary_per_user",
            "user_id",
            unique=True,
            postgresql_where=(is_primary.is_(True)),
        ),
    )
