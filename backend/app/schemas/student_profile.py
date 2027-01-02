
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl


# --------------------------------------------------
# Common types
# --------------------------------------------------

Gender = Literal["female", "male", "other", "prefer_not_to_say"]
SkillCategory = Literal["technical", "soft"]
SkillProficiency = Literal["beginner", "intermediate", "advanced"]
WorkMode = Literal["onsite", "remote", "hybrid"]


# --------------------------------------------------
# Personal profile
# --------------------------------------------------

class StudentPersonalUpdate(BaseModel):
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    date_of_birth: date | None = None
    gender: Gender | None = None
    city: str | None = Field(default=None, max_length=100)
    state: str | None = Field(default=None, max_length=100)
    linkedin_url: HttpUrl | None = None
    github_url: HttpUrl | None = None
    portfolio_url: HttpUrl | None = None
    summary: str | None = Field(default=None, max_length=1000)


class StudentPersonalResponse(StudentPersonalUpdate):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# Academic profile
# --------------------------------------------------

class StudentAcademicUpdate(BaseModel):
    college_name: str | None = Field(default=None, max_length=150)
    degree: str | None = Field(default=None, max_length=150)
    branch: str | None = Field(default=None, max_length=150)
    current_semester: int | None = Field(default=None, ge=1, le=8)
    cgpa: Decimal | None = Field(default=None, ge=0, le=10, max_digits=4, decimal_places=2)
    graduation_year: int | None = Field(default=None, ge=1990, le=2100)
    tenth_percentage: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    twelfth_percentage: Decimal | None = Field(default=None, ge=0, le=100, max_digits=5, decimal_places=2)
    active_backlogs: int | None = Field(default=None, ge=0, le=20)


class StudentAcademicResponse(StudentAcademicUpdate):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# Skills
# --------------------------------------------------

class StudentSkillInput(BaseModel):
    name: str = Field(min_length=2, max_length=50)
    category: SkillCategory
    proficiency: SkillProficiency | None = None


class StudentSkillResponse(BaseModel):
    id: UUID
    name: str
    category: SkillCategory
    proficiency: SkillProficiency | None = None

    model_config = ConfigDict(from_attributes=True)


class StudentSkillsUpdate(BaseModel):
    skills: list[StudentSkillInput] = Field(default_factory=list, max_length=100)

# --------------------------------------------------
# Career preferences
# --------------------------------------------------

class StudentCareerUpdate(BaseModel):
    career_objective: str | None = Field(default=None, max_length=1000)
    preferred_work_mode: WorkMode | None = None
    willing_to_relocate: bool | None = None
    preferred_roles: list[str] = Field(default_factory=list, max_length=10)


class StudentCareerResponse(StudentCareerUpdate):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# Resume metadata
# --------------------------------------------------

class StudentResumeResponse(BaseModel):
    id: UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    is_primary: bool
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------
# Account and complete profile response
# --------------------------------------------------

class StudentAccountResponse(BaseModel):
    id: UUID
    full_name: str
    email: EmailStr
    role: str

    model_config = ConfigDict(from_attributes=True)


class StudentProfileResponse(BaseModel):
    account: StudentAccountResponse
    personal: StudentPersonalResponse | None = None
    academic: StudentAcademicResponse | None = None
    skills: list[StudentSkillResponse] = Field(default_factory=list)
    career: StudentCareerResponse | None = None
    resumes: list[StudentResumeResponse] = Field(default_factory=list)
    completion_percentage: int = Field(ge=0, le=100)
    sections: dict[str, bool] = Field(default_factory=dict)
# --------------------------------------------------
# Resume extraction
# --------------------------------------------------

class ResumeExtractionSuggestions(BaseModel):
    personal: StudentPersonalUpdate | None = None
    academic: StudentAcademicUpdate | None = None
    skills: list[str] = Field(default_factory=list)


class ResumeExtractionResponse(BaseModel):
    suggestions: ResumeExtractionSuggestions
    warnings: list[str] = Field(default_factory=list)

# --------------------------------------------------
# ATS Resume Analysis
# --------------------------------------------------

class ResumeATSCategoryScores(BaseModel):
    contact_information: int
    resume_sections: int
    skills: int
    readability: int
    professional_profile: int


class ResumeATSAnalysisResponse(BaseModel):
    overall_score: int
    rating: str
    category_scores: ResumeATSCategoryScores
    matched_skills: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    word_count: int