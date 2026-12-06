"""Small SQLite repository. Personal data lives outside the tracked source tree."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException
from backend.app.services.workspace_practice import practice_catalog


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(10)}"


class WorkspaceStore:
    def __init__(self, path: Path | None = None):
        self.path = path or Path(os.getenv(
            "SMARTSTUDY_DB_PATH", str(Path(__file__).resolve().parents[3] / ".local" / "workspace.sqlite3")
        ))
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id TEXT PRIMARY KEY, login_key TEXT NOT NULL UNIQUE,
                    name_key TEXT NOT NULL UNIQUE, profile TEXT NOT NULL,
                    password_hash TEXT NOT NULL, salt TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES profiles(id)
                );
                CREATE TABLE IF NOT EXISTS courses (
                    id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES profiles(id),
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS materials (
                    id TEXT PRIMARY KEY, course_id TEXT NOT NULL REFERENCES courses(id),
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS attempts (
                    id TEXT PRIMARY KEY, course_id TEXT NOT NULL REFERENCES courses(id),
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS material_files (
                    material_id TEXT PRIMARY KEY REFERENCES materials(id),
                    sha256 TEXT NOT NULL, content BLOB NOT NULL
                );
                CREATE TABLE IF NOT EXISTS course_guides (
                    course_id TEXT PRIMARY KEY REFERENCES courses(id), payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS suggestions (
                    id TEXT PRIMARY KEY, message TEXT NOT NULL, created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS courses_owner ON courses(owner);
                CREATE INDEX IF NOT EXISTS materials_course ON materials(course_id);
            """)
            self.path.chmod(0o600)
            # A server restart interrupts any in-flight model task; make retry explicit.
            rows = db.execute("SELECT id, payload FROM materials").fetchall()
            for row in rows:
                payload = json.loads(row["payload"])
                if payload.get('understanding', {}).get('status') in {'queued', 'parsing'}:
                    payload['understanding'].update(status='failed', message='服务重启中断了文档理解，原资料已保留，请重新理解文档。')
                    db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(payload, ensure_ascii=False), row['id']))
                if payload.get("status") == "analyzing":
                    payload.update(status="interrupted", analysis_note="服务重启中断了分析，可以重新生成。")
                    db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(payload, ensure_ascii=False), row["id"]))
                if payload.get("study_outline", {}).get("status") == "generating":
                    payload["study_outline"]["status"] = "interrupted"
                    db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(payload, ensure_ascii=False), row["id"]))
            for row in db.execute("SELECT course_id, payload FROM course_guides").fetchall():
                payload = json.loads(row["payload"])
                if payload.get("status") == "generating":
                    payload.update(status="interrupted", message="服务重启中断了生成，已完成的知识点已保留，点击继续生成。")
                    db.execute("UPDATE course_guides SET payload=? WHERE course_id=?", (json.dumps(payload, ensure_ascii=False), row["course_id"]))

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def password_digest(password: str, salt: str) -> str:
        return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 260000).hex()

    def save_suggestion(self, submission_id: str, message: str) -> None:
        with self.connect() as db:
            result = db.execute(
                "INSERT INTO suggestions (id, message, created_at) VALUES (?, ?, ?) ON CONFLICT(id) DO NOTHING",
                (submission_id, message, now()),
            )
            if not result.rowcount:
                saved = db.execute("SELECT message FROM suggestions WHERE id=?", (submission_id,)).fetchone()
                if saved["message"] != message:
                    raise HTTPException(409, "This submission ID is already in use.")

    def find_profile(self, identifier: str):
        key = identifier.strip().casefold()
        with self.connect() as db:
            return db.execute("SELECT * FROM profiles WHERE login_key=? OR name_key=?", (key, key)).fetchone()

    def register(self, identifier: str, name: str, major: str, password: str,
                 preferred_subject: str = "se", *, major_en: str = "", major_zh: str = "") -> dict:
        identifier = identifier.strip() or new_id("STU")
        name, major = name.strip(), major.strip()
        if not name or not major or len(name) > 80 or len(major) > 120 or len(identifier) > 100:
            raise HTTPException(422, "请填写姓名和专业（姓名最多 80 字，专业最多 120 字）。")
        # Prevent ambiguous login by ID versus display name, including cross-column collisions.
        if self.find_profile(identifier) or self.find_profile(name):
            raise HTTPException(409, "这个学号或姓名已经创建过档案，请使用原档案登录。")
        if len(password) < 6:
            raise HTTPException(422, "个人档案密码至少需要 6 位。")
        salt = secrets.token_hex(16)
        profile = dict(id=identifier, name=name, major=major, major_en=major_en.strip(), major_zh=major_zh.strip(),
                       role=major, avatar=name[0],
                       preferred_subject=preferred_subject, subject_label=major,
                       streak_days=0, is_demo=False, workspace_type="personal", is_public=False, public_id=None)
        try:
            with self.connect() as db:
                db.execute("INSERT INTO profiles VALUES (?, ?, ?, ?, ?, ?)", (
                    identifier, identifier.casefold(), name.casefold(), json.dumps(profile, ensure_ascii=False),
                    self.password_digest(password, salt), salt))
        except sqlite3.IntegrityError as error:
            raise HTTPException(409, "该档案已存在，请登录。") from error
        return profile

    def login(self, row, password: str) -> dict:
        if not password:
            raise HTTPException(401, "请填写个人档案密码。")
        if not hmac.compare_digest(row["password_hash"], self.password_digest(password, row["salt"])):
            raise HTTPException(401, "密码不正确，请重试。")
        return json.loads(row["profile"])

    def issue_session(self, owner: str) -> str:
        token = f"sess_{owner}_{secrets.token_urlsafe(32)}"
        with self.connect() as db:
            db.execute("INSERT INTO sessions VALUES (?, ?)", (hashlib.sha256(token.encode()).hexdigest(), owner))
        return token

    def authenticate(self, token: str) -> dict:
        with self.connect() as db:
            row = db.execute("""SELECT p.profile FROM sessions s JOIN profiles p ON p.id=s.owner
                              WHERE s.token_hash=?""", (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
        if not row:
            raise HTTPException(401, "个人档案登录已失效，请重新登录。")
        return json.loads(row["profile"])

    def courses(self, owner: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT payload FROM courses WHERE owner=? ORDER BY rowid", (owner,)).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def update_major(self, owner: str, major: str, major_en: str | None = None,
                     major_zh: str | None = None) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT profile FROM profiles WHERE id=?", (owner,)).fetchone()
            if not row:
                raise HTTPException(401, "请重新登录个人档案。")
            profile = json.loads(row["profile"])
            for key, value in (("major_en", major_en), ("major_zh", major_zh)):
                if value is not None or profile.get("major") != major:
                    profile[key] = value or ""
            profile.update(major=major, role=major, subject_label=major)
            db.execute("UPDATE profiles SET profile=? WHERE id=?", (json.dumps(profile, ensure_ascii=False), owner))
        return profile

    @staticmethod
    def shared_profile(profile: dict) -> dict:
        # Public identifiers are random and independent of login/student IDs.
        return {key: profile.get(key, "") for key in ("public_id", "name", "major", "major_en", "major_zh", "avatar")}

    def set_sharing(self, owner: str, is_public: bool) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT profile FROM profiles WHERE id=?", (owner,)).fetchone()
            if not row:
                raise HTTPException(401, "请重新登录个人档案。")
            profile = json.loads(row["profile"])
            profile["is_public"] = is_public
            if is_public and not profile.get("public_id"):
                profile["public_id"] = new_id("share")
            db.execute("UPDATE profiles SET profile=? WHERE id=?", (json.dumps(profile, ensure_ascii=False), owner))
        return profile

    def public_profiles(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT profile FROM profiles ORDER BY rowid").fetchall()
        return [self.shared_profile(profile) for row in rows
                if (profile := json.loads(row["profile"])).get("is_public") is True and profile.get("public_id")]

    def published_owner(self, public_id: str) -> dict:
        # Recheck publication on every request, including image/region requests.
        sample = public_id == "sample-study-materials"
        with self.connect() as db:
            if sample:
                source_id = os.getenv("SMARTSTUDY_SAMPLE_PROFILE_ID", "STU-26110")
                rows = db.execute("SELECT profile FROM profiles WHERE id=?", (source_id,)).fetchall()
            else:
                rows = db.execute("SELECT profile FROM profiles").fetchall()
        for row in rows:
            profile = json.loads(row["profile"])
            if profile.get("is_public") is True and profile.get("public_id") and (
                sample or profile["public_id"] == public_id
            ):
                return profile
        raise HTTPException(404, "这个档案未公开或已停止公开。")

    def course(self, owner: str, course_id: str) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT payload FROM courses WHERE owner=? AND id=?", (owner, course_id)).fetchone()
        if not row:
            raise HTTPException(404, "没有找到这门课程。")
        return json.loads(row["payload"])

    def create_course(self, owner: str, values: dict) -> dict:
        course = dict(id=new_id("course"), **values, created_at=now())
        with self.connect() as db:
            db.execute("INSERT INTO courses VALUES (?, ?, ?)", (course["id"], owner, json.dumps(course, ensure_ascii=False)))
        return course

    def update_course_names(self, owner: str, course_id: str, values: dict) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT payload FROM courses WHERE owner=? AND id=?", (owner, course_id)).fetchone()
            if not row:
                raise HTTPException(404, "没有找到这门课程。")
            course = json.loads(row["payload"])
            course.update(values)
            db.execute("UPDATE courses SET payload=? WHERE owner=? AND id=?", (
                json.dumps(course, ensure_ascii=False), owner, course_id))
        return course

    def delete_course(self, owner: str, course_id: str):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM courses WHERE owner=? AND id=?", (owner, course_id)).fetchone():
                raise HTTPException(404, "没有找到这门课程。")
            guide = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
            materials = (json.loads(row["payload"]) for row in db.execute(
                "SELECT payload FROM materials WHERE course_id=?", (course_id,)
            ))
            if (guide and json.loads(guide["payload"]).get("status") == "generating") or any(
                item.get("status") == "analyzing" or item.get("understanding", {}).get("status") in {"queued", "parsing"}
                for item in materials
            ):
                raise HTTPException(409, "课程资料正在处理，请等待完成后再删除课程。")

            db.execute("DELETE FROM material_files WHERE material_id IN (SELECT id FROM materials WHERE course_id=?)",
                       (course_id,))
            db.execute("DELETE FROM materials WHERE course_id=?", (course_id,))
            db.execute("DELETE FROM attempts WHERE course_id=?", (course_id,))
            db.execute("DELETE FROM course_guides WHERE course_id=?", (course_id,))
            db.execute("DELETE FROM courses WHERE owner=? AND id=?", (owner, course_id))

    def materials(self, course_id: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT payload FROM materials WHERE course_id=? ORDER BY rowid", (course_id,)).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def material(self, owner: str, course_id: str, material_id: str) -> dict:
        self.course(owner, course_id)
        return next((item for item in self.materials(course_id) if item["id"] == material_id), None) or self.missing_material()

    @staticmethod
    def missing_material():
        raise HTTPException(404, "没有找到这份课程资料。")

    def save_material(self, course_id: str, material: dict, source: bytes | None = None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT payload FROM materials WHERE id=?", (material["id"],)).fetchone()
            if source is not None or not existing:
                if not db.execute("SELECT 1 FROM courses WHERE id=?", (course_id,)).fetchone():
                    raise HTTPException(404, "没有找到这门课程。")
                running = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
                if running and json.loads(running["payload"]).get("status") == "generating":
                    raise HTTPException(409, "正在生成图文笔记，请完成后再添加下一套资料。")
            if existing:
                saved = json.loads(existing["payload"])
                material = {**material, **{key: saved[key] for key in (
                    "outline_points", "slide_briefs", "study_outline", "outline_candidate_translations",
                ) if key in saved}}
            db.execute("""INSERT INTO materials VALUES (?, ?, ?)
                          ON CONFLICT(id) DO UPDATE SET payload=excluded.payload""",
                       (material["id"], course_id, json.dumps(material, ensure_ascii=False)))
            if source is not None:
                db.execute("""INSERT INTO material_files VALUES (?, ?, ?)
                              ON CONFLICT(material_id) DO UPDATE SET sha256=excluded.sha256, content=excluded.content""",
                           (material["id"], hashlib.sha256(source).hexdigest(), source))

    def material_source(self, owner: str, course_id: str, material_id: str) -> bytes:
        self.material(owner, course_id, material_id)
        with self.connect() as db:
            row = db.execute("SELECT content FROM material_files WHERE material_id=?", (material_id,)).fetchone()
        if not row:
            raise HTTPException(404, "旧资料未保存原文件，请重新上传以启用原图与原页核对。")
        return row["content"]

    def material_fingerprints(self, course_id: str) -> dict[str, str]:
        with self.connect() as db:
            rows = db.execute("SELECT f.material_id, f.sha256 FROM material_files f JOIN materials m "
                              "ON m.id=f.material_id WHERE m.course_id=?", (course_id,))
            return {row["material_id"]: row["sha256"] for row in rows}

    def claim_study_outline(self, owner: str, course_id: str, material_id: str, cache_key: str,
                            translation_target: str | None = None):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id "
                             "WHERE m.id=? AND c.id=? AND c.owner=?", (material_id, course_id, owner)).fetchone()
            if not row:
                self.missing_material()
            material = json.loads(row["payload"])
            state = material.get("study_outline", {})
            if translation_target and (state.get("cache_key") != cache_key or not state.get("nodes")):
                raise HTTPException(409, "Please reopen the study outline and try again.")
            if state.get("status") == "generating":
                return state, False
            if state.get("status") == "ready" and state.get("cache_key") == cache_key:
                translated = translation_target and all(node.get(f"title_{translation_target}") for node in state["nodes"])
                if not translation_target or translated:
                    return state, False
            checkpoint = {key: state[key] for key in ("nodes", "title", "title_en", "title_zh", "done", "total") if key in state} if (
                state.get("cache_key") == cache_key and state.get("nodes")
            ) else {"done": 0}
            state = {**checkpoint, "job_id": new_id("outline"), "status": "generating", "cache_key": cache_key}
            if translation_target:
                state["translation_target"] = translation_target
            material["study_outline"] = state
            db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(material, ensure_ascii=False), material_id))
            return state, True

    def update_study_outline(self, owner: str, course_id: str, material_id: str, job_id: str, update: dict):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id "
                             "WHERE m.id=? AND c.id=? AND c.owner=?", (material_id, course_id, owner)).fetchone()
            if not row:
                return
            material = json.loads(row["payload"])
            state = material.get("study_outline", {})
            if state.get("job_id") != job_id or state.get("status") != "generating":
                return
            state.update(update)
            db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(material, ensure_ascii=False), material_id))

    def save_candidate_translations(self, owner: str, course_id: str, material_id: str, language: str,
                                    entries: dict[str, dict[str, str]]) -> None:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id "
                             "WHERE m.id=? AND c.id=? AND c.owner=?", (material_id, course_id, owner)).fetchone()
            if not row:
                self.missing_material()
            material = json.loads(row["payload"])
            cache = material.setdefault("outline_candidate_translations", {}).setdefault(language, {})
            cache.update(entries)
            # A changed source produces a new key. Limit the history kept with each material.
            for key in list(cache)[:-512]:
                del cache[key]
            db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(material, ensure_ascii=False), material_id))

    def save_outline_point(self, owner: str, course_id: str, material_id: str,
                           values: dict, point_id: str | None = None) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id "
                "WHERE m.id=? AND c.id=? AND c.owner=?", (material_id, course_id, owner)
            ).fetchone()
            if not row:
                self.missing_material()
            material = json.loads(row["payload"])
            source_id = values.get("source_id")
            if source_id is not None and not any(page["id"] == source_id for page in material["pages"]):
                prefix = f"{material_id}:p"
                suffix = source_id[len(prefix):]
                if not (material.get("has_source") and material["filename"].lower().endswith((".pdf", ".pptx"))
                        and source_id.startswith(prefix) and suffix.isascii() and suffix.isdecimal()
                        and 1 <= int(suffix) <= material["page_count"] and str(int(suffix)) == suffix):
                    raise HTTPException(422, "该页不属于这份资料，请重新选择。")
            points = material.setdefault("outline_points", [])
            parent_id = values.get("parent_id")
            if parent_id is not None:
                by_id = {item["id"]: item for item in points}
                seen = {point_id}
                while parent_id is not None:
                    if parent_id in seen or parent_id not in by_id:
                        raise HTTPException(422, "请选择这份课件中有效的上级知识点。")
                    seen.add(parent_id)
                    parent_id = by_id[parent_id].get("parent_id")
            if point_id is None:
                if len(points) >= 300:
                    raise HTTPException(422, "每份资料最多可保存 300 个知识点。")
                point = dict(id=new_id("point"), mastered=False, **values)
                points.append(point)
            else:
                point = next((item for item in points if item["id"] == point_id), None)
                if point is None:
                    raise HTTPException(404, "没有找到这个知识点。")
                point.update(values)
            db.execute("UPDATE materials SET payload=? WHERE id=?",
                       (json.dumps(material, ensure_ascii=False), material_id))
        return point

    def save_slide_brief(self, owner: str, course_id: str, material_id: str,
                         number: int, language: str, brief: dict) -> dict:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id "
                "WHERE m.id=? AND c.id=? AND c.owner=?", (material_id, course_id, owner)
            ).fetchone()
            if not row:
                self.missing_material()
            material = json.loads(row["payload"])
            if not 1 <= number <= material["page_count"]:
                raise HTTPException(404, "没有找到这一页。")
            page_briefs = material.setdefault("slide_briefs", {}).setdefault(str(number), {})
            brief = page_briefs.setdefault(language, brief)
            db.execute("UPDATE materials SET payload=? WHERE id=?",
                       (json.dumps(material, ensure_ascii=False), material_id))
        return brief

    def claim_analysis(self, material_id: str) -> bool:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT payload FROM materials WHERE id=?", (material_id,)).fetchone()
            if not row:
                return False
            data = json.loads(row["payload"])
            if data.get('understanding', {}).get('status') in {'queued', 'parsing'}:
                raise HTTPException(409, '文档结构与公式仍在识别，请完成后再生成讲解。')
            if data.get("status") == "analyzing":
                return False
            data.update(status="analyzing", analysis_note="正在逐批生成双语讲解…")
            db.execute("UPDATE materials SET payload=? WHERE id=?", (json.dumps(data, ensure_ascii=False), material_id))
        return True

    def claim_understanding(self, owner: str, course_id: str, material_id: str, engine: str = 'docling') -> tuple[dict, bool]:
        """Serialize parser jobs against generation, deletion and other parser jobs."""
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM courses WHERE id=? AND owner=?', (course_id, owner)).fetchone():
                raise HTTPException(404, '没有找到这门课程。')
            row = db.execute('SELECT payload FROM materials WHERE id=? AND course_id=?', (material_id, course_id)).fetchone()
            if not row:
                raise HTTPException(404, '没有找到这份课程资料。')
            material = json.loads(row['payload'])
            state = material.get('understanding', {})
            if state.get('status') in {'queued', 'parsing'}:
                return state, False
            guide = db.execute('SELECT payload FROM course_guides WHERE course_id=?', (course_id,)).fetchone()
            if material.get('status') == 'analyzing' or guide and json.loads(guide['payload']).get('status') == 'generating':
                raise HTTPException(409, '正在生成讲解，请完成后再重新理解文档。')
            if not db.execute('SELECT 1 FROM material_files WHERE material_id=?', (material_id,)).fetchone():
                raise HTTPException(422, '旧资料没有保存原文件，请重新上传。')
            state = dict(status='queued', engine=engine, job_id=new_id('parse'), message='已排队，准备在本机理解文档。')
            material['understanding'] = state
            db.execute('UPDATE materials SET payload=? WHERE id=?', (json.dumps(material, ensure_ascii=False), material_id))
            return state, True

    def update_understanding(self, owner, course_id, material_id, job_id, update, material_update=None) -> bool:
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT m.payload FROM materials m JOIN courses c ON c.id=m.course_id '
                             'WHERE m.id=? AND c.id=? AND c.owner=?', (material_id, course_id, owner)).fetchone()
            if not row:
                return False
            material = json.loads(row['payload'])
            state = material.get('understanding', {})
            if state.get('job_id') != job_id or state.get('status') not in {'queued', 'parsing'}:
                return False
            if material_update:
                material.update(material_update)
                if "pages" in material_update:
                    material.pop("study_outline", None)
            state.update(update)
            material['understanding'] = state
            db.execute('UPDATE materials SET payload=? WHERE id=?', (json.dumps(material, ensure_ascii=False), material_id))
            return True

    def delete_materials(self, owner: str, course_id: str, material_id: str | None = None):
        """Atomically remove owned sources and content derived from those sources."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM courses WHERE owner=? AND id=?", (owner, course_id)).fetchone():
                raise HTTPException(404, "没有找到这门课程。")
            materials = [json.loads(row['payload']) for row in db.execute(
                "SELECT payload FROM materials WHERE course_id=?", (course_id,))]
            selected = [item for item in materials if material_id is None or item['id'] == material_id]
            if material_id and not selected:
                self.missing_material()
            if not selected:
                return
            guide = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
            if any(item.get('status') == 'analyzing' for item in selected) or (guide and json.loads(guide['payload']).get('status') == 'generating'):
                raise HTTPException(409, "相关资料正在 AI 分析或生成知识点大全，请等待完成后再删除。")
            sources = {page['id'] for item in selected for page in item['pages']}
            exercises = {exercise['id'] for item in selected for exercise in item['exercises']}
            for row in db.execute("SELECT id, payload FROM attempts WHERE course_id=?", (course_id,)).fetchall():
                attempt = json.loads(row['payload'])
                if attempt.get('source_id') in sources or set(attempt.get('source_ids', [])) & sources or attempt.get('exercise_id') in exercises:
                    db.execute("DELETE FROM attempts WHERE id=?", (row['id'],))
            for item in selected:
                db.execute("DELETE FROM material_files WHERE material_id=?", (item['id'],))
                db.execute("DELETE FROM materials WHERE course_id=? AND id=?", (course_id, item['id']))
            # Cross-source summaries may contain the removed content; discard all guide checkpoints.
            db.execute("DELETE FROM course_guides WHERE course_id=?", (course_id,))

    def save_attempt(self, course_id: str, attempt: dict):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            materials = [json.loads(row['payload']) for row in db.execute(
                "SELECT payload FROM materials WHERE course_id=?", (course_id,))]
            row = db.execute('SELECT payload FROM course_guides WHERE course_id=?', (course_id,)).fetchone()
            guide = json.loads(row['payload']) if row else None
            if not any(exercise['id'] == attempt['exercise_id'] for exercise in practice_catalog(materials, guide)):
                raise HTTPException(409, "原资料已移除，无法保存这道例题的作答。请刷新课程。")
            db.execute("INSERT INTO attempts VALUES (?, ?, ?)", (
                new_id("attempt"), course_id, json.dumps(attempt, ensure_ascii=False)))

    def guide(self, course_id: str) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
        return json.loads(row["payload"]) if row else None

    def claim_guide(self, course_id: str, candidate: dict, restart: bool = False) -> tuple[dict, bool]:
        """One task per course; resumable checkpoints never contain provider credentials."""
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            if not db.execute("SELECT 1 FROM courses WHERE id=?", (course_id,)).fetchone():
                raise HTTPException(404, "没有找到这门课程。")
            if any(json.loads(row['payload']).get('understanding', {}).get('status') in {'queued', 'parsing'}
                   for row in db.execute('SELECT payload FROM materials WHERE course_id=?', (course_id,))):
                raise HTTPException(409, '正在理解文档结构与公式，请完成后再生成知识讲解。')
            if candidate.get('source_material_versions'):
                versions = {m['id']: hashlib.sha256(json.dumps(m['pages'], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                            for row in db.execute('SELECT payload FROM materials WHERE course_id=?', (course_id,))
                            for m in [json.loads(row['payload'])]}
                if versions != candidate['source_material_versions']:
                    raise HTTPException(409, '文档理解结果已更新，请刷新后重新生成知识讲解。')
            if 'source_page_ids' in candidate:
                pages = sorted(page['id'] for row in db.execute("SELECT payload FROM materials WHERE course_id=?", (course_id,))
                               for page in json.loads(row['payload'])['pages'])
                if pages != candidate['source_page_ids']:
                    raise HTTPException(409, "课程资料已变化，请刷新后重新生成知识点大全。")
            row = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
            current = json.loads(row["payload"]) if row else None
            if current and current.get("status") == "generating":
                return current, False
            if current and not restart and current.get("fingerprint") == candidate["fingerprint"] and current.get("model_signature") == candidate["model_signature"]:
                if current.get("status") == "ready":
                    return current, False
                candidate.update(sections=current.get("sections", []), completed_batches=current.get("completed_batches", 0),
                                 processed_pages=current.get("processed_pages", 0),
                                 overview=current.get("overview"), summary_cache=current.get("summary_cache", {}),
                                 completed_batch_indexes=current.get('completed_batch_indexes', list(range(current.get('completed_batches', 0)))),
                                 pending_sections=current.get('pending_sections', {}), batch_errors=current.get('batch_errors', {}))
                candidate['core_sections'] = current.get('core_sections', {})
                if current.get('pending_section'):
                    candidate['pending_section'] = current['pending_section']
            db.execute("INSERT INTO course_guides VALUES (?, ?) ON CONFLICT(course_id) DO UPDATE SET payload=excluded.payload",
                       (course_id, json.dumps(candidate, ensure_ascii=False)))
        return candidate, True

    def save_guide(self, course_id: str, payload: dict) -> bool:
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT payload FROM course_guides WHERE course_id=?", (course_id,)).fetchone()
            if not row or json.loads(row["payload"]).get("generation_id") != payload["generation_id"]:
                return False
            # Chapter selection may change while a model request is in flight.
            # Merge it under the same transaction instead of overwriting it.
            current = json.loads(row['payload'])
            if 'priority_module_id' in current:
                payload['priority_module_id'] = current['priority_module_id']
            db.execute("UPDATE course_guides SET payload=? WHERE course_id=?", (json.dumps(payload, ensure_ascii=False), course_id))
        return True

    def prioritize_guide(self, course_id: str, generation_id: str, module_id: str) -> dict:
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT payload FROM course_guides WHERE course_id=?', (course_id,)).fetchone()
            guide = json.loads(row['payload']) if row else {}
            if guide.get('generation_id') != generation_id or guide.get('status') != 'generating':
                raise HTTPException(409, '生成任务已更新，请刷新课程。')
            if module_id not in {m['id'] for m in guide.get('curriculum', {}).get('modules', [])}:
                raise HTTPException(422, '课程中没有这个知识模块。')
            guide['priority_module_id'] = module_id
            db.execute('UPDATE course_guides SET payload=? WHERE course_id=?', (json.dumps(guide, ensure_ascii=False), course_id))
        return {'module_id': module_id}

    def attempts(self, course_id: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute("SELECT payload FROM attempts WHERE course_id=? ORDER BY rowid", (course_id,)).fetchall()
        return [json.loads(row["payload"]) for row in rows]


workspace_store = WorkspaceStore()
