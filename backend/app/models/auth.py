"""
Pydantic data models for Student Authentication & Identity Management.
Conforms to specs/001-landing-and-auth-portal/contracts/portal-auth-contracts.md
"""

from typing import List, Optional
from pydantic import Field

from backend.app.models.common import CamelModel


class StudentProfile(CamelModel):
    """Represents a student learner profile with academic metadata."""
    id: str = Field(..., description="Student matriculation ID or identifier", example="50106070")
    name: str = Field(..., description="Student full name", example="吴宇轩")
    role: str = Field(..., description="Academic role or program description", example="BSc BMIS · Project Manager")
    avatar: str = Field(..., description="Avatar character or icon", example="吴")
    preferred_subject: str = Field("law", description="Initial enrolled discipline", example="law")
    subject_label: Optional[str] = Field("⚖️ 民商法学", description="Human-readable subject name")
    streak_days: int = Field(3, description="Continuous study streak in days", ge=0)
    major: str = Field("BSc BMIS", max_length=120)
    major_en: str = Field(default="", max_length=120)
    major_zh: str = Field(default="", max_length=120)
    is_demo: bool = True
    workspace_type: str = "demo"
    is_public: bool = False
    public_id: Optional[str] = None


class LoginRequest(CamelModel):
    """Request payload for student login."""
    student_id: str = Field(..., description="Student ID or name", example="50106070")
    password: Optional[str] = Field(None, description="Access credential (optional in PoC demo)", example="123456")


class RegisterRequest(CamelModel):
    """Request payload for creating a new student profile."""
    student_id: str = Field(..., description="Student ID", example="50106099")
    name: str = Field(..., description="Full student name", example="陈同学")
    preferred_subject: str = Field("se", description="Major discipline code", example="se")
    major: str = Field("自主学习", min_length=1, max_length=120)
    major_en: str = Field(default="", max_length=120)
    major_zh: str = Field(default="", max_length=120)
    password: Optional[str] = Field(None, description="Password credential", example="123456")


class AuthResponse(CamelModel):
    """Standard authentication response."""
    status: str = Field("ok", example="ok")
    message: str = Field("Login successful", example="Login successful")
    session_token: str = Field(..., example="sess_50106070_20261017")
    user: StudentProfile


class DemoUsersResponse(CamelModel):
    """List of pre-configured group demo student accounts."""
    status: str = Field("ok", example="ok")
    total: int = Field(..., example=1)
    data: List[StudentProfile]
