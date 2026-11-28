"""
Student Authentication and Profile Management Service.
Handles student identification, demo account switching, and profile state.
"""

from datetime import datetime
from typing import Dict, List, Optional
from backend.app.models.auth import StudentProfile, AuthResponse, DemoUsersResponse
from backend.app.services.workspace_store import workspace_store
from fastapi import HTTPException


# One password-free sample; personal learners authenticate against SQLite.
DEMO_STUDENTS: List[StudentProfile] = [
    StudentProfile(id="50106070", name="吴宇轩", role="BSc BMIS · 组长 / 项目经理",
                   avatar="吴", preferred_subject="se", subject_label="⚙️ 软件工程", streak_days=0)
]

SUBJECT_LABELS: Dict[str, str] = {
    "law": "⚖️ 民商法学",
    "cs": "💻 计算机体系结构",
    "econ": "📈 计量经济学",
    "se": "⚙️ 软件工程"
}


class AuthService:
    """Authentication and identity service implementation."""

    @classmethod
    def get_demo_users(cls) -> DemoUsersResponse:
        """Return the single sample account."""
        users = DEMO_STUDENTS
        return DemoUsersResponse(
            status="ok",
            total=len(users),
            data=users
        )

    @classmethod
    def login(cls, student_id: str, password: Optional[str] = None) -> AuthResponse:
        """
        Authenticate by student ID or name.
        Only the sample is password-free. Personal profiles must already exist and authenticate.
        """
        clean_id = student_id.strip() if student_id else ""
        if not clean_id:
            clean_id = "50106070"

        # 1. Match against pre-configured student roster
        matched = next(
            (s for s in DEMO_STUDENTS if s.id.lower() == clean_id.lower() or s.name.lower() == clean_id.lower()),
            None
        )

        if matched:
            user = matched
        else:
            row = workspace_store.find_profile(clean_id)
            if not row:
                raise HTTPException(401, "没有找到个人档案，请先新建档案；仅吴宇轩样板支持免密体验。")
            profile = workspace_store.login(row, password or "")
            user = StudentProfile(**profile)
            return AuthResponse(status="ok", message=f"Welcome, {user.name}!", user=user,
                                session_token=workspace_store.issue_session(user.id))

        timestamp = datetime.now().strftime("%Y%m%d%H%M")
        token = f"sess_{user.id}_{timestamp}"

        return AuthResponse(
            status="ok",
            message=f"Welcome back, {user.name}!",
            session_token=token,
            user=user
        )

    @classmethod
    def register(
        cls,
        student_id: str,
        name: str,
        preferred_subject: str = "se",
        password: Optional[str] = None,
        major: str = "自主学习",
        major_en: str = "",
        major_zh: str = "",
    ) -> AuthResponse:
        """Register a newly provisioned student profile."""
        clean_id = student_id.strip() if student_id else ""
        clean_name = name.strip() if name else "新同学"
        reserved = {value.casefold() for student in DEMO_STUDENTS for value in (student.id, student.name)}
        if clean_id.casefold() in reserved or clean_name.casefold() in reserved:
            raise HTTPException(409, "该身份为演示档案，请直接登录或使用其他姓名。")
        profile = workspace_store.register(clean_id, clean_name, major, password or "", preferred_subject,
                                           major_en=major_en, major_zh=major_zh)
        user = StudentProfile(**profile)
        token = workspace_store.issue_session(user.id)

        return AuthResponse(
            status="ok",
            message=f"Account created successfully for {user.name}.",
            session_token=token,
            user=user
        )
