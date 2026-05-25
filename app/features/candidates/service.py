from __future__ import annotations

import os
import secrets
import json
import logging
import uuid
from datetime import date
from datetime import datetime, timezone
from datetime import timedelta
from pathlib import Path
from urllib import request as urlrequest

from jose import JWTError, jwt
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.features.candidates.models import (
    Candidate,
    CandidateDocument,
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
)
from app.features.candidates.resume_parser import (
    extract_text_from_docx,
    extract_text_from_pdf,
    parse_resume_text,
)
from app.features.candidates.schemas import CandidateCreate, CandidateUpdate
from app.features.settings.models import SystemSetting


# Candidate artifacts default to uploads root (no storage/ indirection).
STORAGE_ROOT = Path(os.getenv("ATS_STORAGE_PATH") or (Path.cwd() / "uploads"))
logger = logging.getLogger(__name__)


class CandidateService:
    def __init__(self, db: Session):
        self.db = db

    def seed_if_empty(self) -> None:
        # Never auto-seed candidates during tests.
        if settings.env.lower() == "test" or os.getenv("PYTEST_CURRENT_TEST"):
            return
        if os.getenv("ATS_DISABLE_DEMO_SEED", "").strip().lower() in {"1", "true", "yes"}:
            return
        if self.db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False)).count() > 0:
            return
        demo = [
            ("Aarav", "Sharma", "aarav.sharma@example.in", "+919000000001", 7, "Bengaluru", "Sourced"),
            ("Ishita", "Verma", "ishita.verma@example.in", "+919000000002", 5, "Mumbai", "Screened"),
            ("Rohan", "Mehta", "rohan.mehta@example.in", "+919000000003", 6, "Hyderabad", "Submitted"),
            ("Priya", "Nair", "priya.nair@example.in", "+919000000004", 4, "Chennai", "Interview Scheduled"),
            ("Karthik", "Reddy", "karthik.reddy@example.in", "+919000000005", 8, "Pune", "Sourced"),
            ("Neha", "Gupta", "neha.gupta@example.in", "+919000000006", 4, "Gurugram", "Screened"),
            ("Vikram", "Singh", "vikram.singh@example.in", "+919000000007", 9, "Noida", "Submitted"),
            ("Ananya", "Iyer", "ananya.iyer@example.in", "+919000000008", 5, "Kolkata", "Sourced"),
            ("Aditya", "Kulkarni", "aditya.kulkarni@example.in", "+919000000009", 6, "Ahmedabad", "Screened"),
            ("Sneha", "Patel", "sneha.patel@example.in", "+919000000010", 4, "Jaipur", "Submitted"),
            ("Rahul", "Bose", "rahul.bose@example.in", "+919000000011", 7, "Kochi", "Interview Scheduled"),
            ("Pooja", "Mishra", "pooja.mishra@example.in", "+919000000012", 5, "Lucknow", "Sourced"),
            ("Sanjay", "Das", "sanjay.das@example.in", "+919000000013", 6, "Indore", "Screened"),
            ("Meera", "Joshi", "meera.joshi@example.in", "+919000000014", 5, "Visakhapatnam", "Submitted"),
            ("Nikhil", "Arora", "nikhil.arora@example.in", "+919000000015", 6, "Delhi", "Sourced"),
            ("Kavya", "Menon", "kavya.menon@example.in", "+919000000016", 3, "Coimbatore", "Screened"),
            ("Manish", "Rao", "manish.rao@example.in", "+919000000017", 7, "Bengaluru", "Submitted"),
            ("Divya", "Bhat", "divya.bhat@example.in", "+919000000018", 4, "Mysuru", "Sourced"),
            ("Harish", "Pillai", "harish.pillai@example.in", "+919000000019", 8, "Trivandrum", "Interview Scheduled"),
            ("Lakshmi", "Krishnan", "lakshmi.krishnan@example.in", "+919000000020", 5, "Chennai", "Screened"),
        ]
        now = datetime.now(timezone.utc)
        for first, last, email, phone, exp, location, status in demo:
            self.db.add(
                Candidate(
                    fld_candidate_code=self._next_candidate_code(),
                    fld_first_name=first,
                    fld_last_name=last,
                    fld_email=email,
                    fld_phone=phone,
                    fld_total_experience=exp,
                    fld_current_location=location,
                    fld_status=status,
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )
        self.db.commit()

    def _get_setting(self, key: str, default: str) -> str:
        row = self.db.query(SystemSetting).filter(SystemSetting.fld_key == key).first()
        return (row.fld_value or default) if row else default

    def _next_candidate_code(self) -> str:
        prefix = self._get_setting("candidate_id_prefix", "CA").upper().strip() or "CA"
        try:
            digits = int(self._get_setting("candidate_id_digits", "4"))
        except ValueError:
            digits = 4
        rows = (
            self.db.query(Candidate.fld_candidate_code)
            .filter(Candidate.fld_is_deleted.is_(False), Candidate.fld_candidate_code.isnot(None))
            .all()
        )
        max_num = 0
        for (code,) in rows:
            raw = str(code or "").strip().upper()
            if not raw.startswith(prefix):
                continue
            suffix = raw[len(prefix):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
        return f"{prefix}{max_num + 1:0{digits}d}"

    def list(
        self,
        search: str | None,
        location: str | None,
        status: str | None,
        expected_ctc_min: float | None,
        expected_ctc_max: float | None,
        created_from: date | None,
        created_to: date | None,
        experience_min: float | None = None,
        experience_max: float | None = None,
        notice_period_max: int | None = None,
        current_company: str | None = None,
        skills_all: list[str] | None = None,
        skills_or: list[str] | None = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "fld_created_at",
        sort_order: str = "desc",
    ) -> tuple[list[Candidate], int]:
        q = self.db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False))
        if search:
            like = f"%{search.lower()}%"
            full_name = func.lower(
                func.trim(func.coalesce(Candidate.fld_first_name, "") + " " + func.coalesce(Candidate.fld_last_name, ""))
            )
            skill_exists = (
                self.db.query(CandidateSkill.fld_id)
                .filter(
                    CandidateSkill.fld_candidate_id == Candidate.fld_id,
                    CandidateSkill.fld_is_deleted.is_(False),
                    func.lower(func.coalesce(CandidateSkill.fld_skill_name, "")).like(like),
                )
                .exists()
            )
            doc_text_exists = (
                self.db.query(CandidateDocument.fld_id)
                .filter(
                    CandidateDocument.fld_candidate_id == Candidate.fld_id,
                    CandidateDocument.fld_is_deleted.is_(False),
                    func.lower(func.coalesce(CandidateDocument.fld_extracted_text, "")).like(like),
                )
                .exists()
            )
            q = q.filter(
                full_name.like(like)
                | func.lower(func.coalesce(Candidate.fld_email, "")).like(like)
                | func.lower(func.coalesce(Candidate.fld_phone, "")).like(like)
                | func.lower(func.coalesce(Candidate.fld_candidate_code, "")).like(like)
                | func.lower(func.coalesce(Candidate.fld_current_designation, "")).like(like)
                | func.lower(func.coalesce(Candidate.fld_summary, "")).like(like)
                | skill_exists
                | doc_text_exists
            )
        if location:
            q = q.filter(func.lower(func.coalesce(Candidate.fld_current_location, "")).like(f"%{location.lower()}%"))
        if status:
            q = q.filter(func.lower(func.coalesce(Candidate.fld_status, "")) == status.lower())
        if expected_ctc_min is not None:
            q = q.filter(Candidate.fld_expected_ctc >= expected_ctc_min)
        if expected_ctc_max is not None:
            q = q.filter(Candidate.fld_expected_ctc <= expected_ctc_max)
        if created_from is not None:
            start_dt = datetime.combine(created_from, datetime.min.time(), tzinfo=timezone.utc)
            q = q.filter(Candidate.fld_created_at >= start_dt)
        if created_to is not None:
            end_dt = datetime.combine(created_to, datetime.max.time(), tzinfo=timezone.utc)
            q = q.filter(Candidate.fld_created_at <= end_dt)

        if experience_min is not None:
            q = q.filter(Candidate.fld_total_experience >= experience_min)
        if experience_max is not None:
            q = q.filter(Candidate.fld_total_experience <= experience_max)
        if notice_period_max is not None:
            q = q.filter(
                or_(
                    Candidate.fld_notice_period.is_(None),
                    Candidate.fld_notice_period <= notice_period_max,
                )
            )
        if current_company and current_company.strip():
            cc = f"%{current_company.strip().lower()}%"
            q = q.filter(func.lower(func.coalesce(Candidate.fld_current_company, "")).like(cc))
        for skill in skills_all or []:
            sk = f"%{str(skill).strip().lower()}%"
            sub = exists(
                select(1)
                .select_from(CandidateSkill)
                .where(
                    CandidateSkill.fld_candidate_id == Candidate.fld_id,
                    CandidateSkill.fld_is_deleted.is_(False),
                    func.lower(func.coalesce(CandidateSkill.fld_skill_name, "")).like(sk),
                )
            )
            q = q.filter(sub)
        if skills_or:
            ors = []
            for skill in skills_or:
                sk = f"%{str(skill).strip().lower()}%"
                ors.append(
                    exists(
                        select(1)
                        .select_from(CandidateSkill)
                        .where(
                            CandidateSkill.fld_candidate_id == Candidate.fld_id,
                            CandidateSkill.fld_is_deleted.is_(False),
                            func.lower(func.coalesce(CandidateSkill.fld_skill_name, "")).like(sk),
                        )
                    )
                )
            q = q.filter(or_(*ors))

        allowed = {
            "fld_created_at",
            "fld_updated_at",
            "fld_first_name",
            "fld_last_name",
            "fld_email",
            "fld_status",
            "fld_candidate_code",
        }
        sort_by = (sort_by or "fld_created_at").strip()
        if sort_by not in allowed:
            sort_by = "fld_created_at"
        sort_col = getattr(Candidate, sort_by, Candidate.fld_created_at)
        order = (sort_order or "desc").strip().lower()
        q = q.order_by(sort_col.asc() if order == "asc" else sort_col.desc())

        total = q.count()
        items = q.offset((page - 1) * page_size).limit(page_size).all()
        return items, total

    def get(self, candidate_id):
        return (
            self.db.query(Candidate)
            .filter(Candidate.fld_id == candidate_id, Candidate.fld_is_deleted.is_(False))
            .first()
        )

    def find_duplicate_candidates(
        self, email: str | None, phone: str | None, exclude_candidate_id=None
    ) -> list[Candidate]:
        from app.features.search.service import find_duplicates

        return find_duplicates(self.db, email, phone, exclude_candidate_id=exclude_candidate_id)

    def create(self, body: CandidateCreate, created_by: str | None = None) -> Candidate:
        has_email = bool(body.fld_email and str(body.fld_email).strip())
        has_phone = bool(body.fld_phone and str(body.fld_phone).strip())
        if has_email or has_phone:
            dup = self.find_duplicate_candidates(body.fld_email, body.fld_phone)
            if dup:
                from fastapi import HTTPException, status

                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="A candidate with this email or phone already exists",
                )
        now = datetime.now(timezone.utc)
        payload = body.model_dump()
        skill_items = payload.pop("skills", []) or []
        exp_items = payload.pop("experience", []) or []
        edu_items = payload.pop("education", []) or []

        cand = Candidate(**payload)
        cand.fld_candidate_code = self._next_candidate_code()
        if created_by:
            try:
                cand.fld_created_by = uuid.UUID(str(created_by))
            except Exception:
                cand.fld_created_by = None
        cand.fld_is_deleted = False
        cand.fld_created_at = now
        cand.fld_updated_at = now
        self.db.add(cand)
        self.db.flush()

        self._replace_skills(cand.fld_id, skill_items)
        self._replace_experience(cand.fld_id, exp_items)
        self._replace_education(cand.fld_id, edu_items)
        self.db.commit()
        self.db.refresh(cand)
        return cand

    def update(self, cand: Candidate, body: CandidateUpdate) -> Candidate:
        data = body.model_dump(exclude_unset=True)
        skill_items = data.pop("skills", None)
        exp_items = data.pop("experience", None)
        edu_items = data.pop("education", None)
        for k, v in data.items():
            setattr(cand, k, v)
        cand.fld_updated_at = datetime.now(timezone.utc)
        if skill_items is not None:
            self._replace_skills(cand.fld_id, skill_items)
        if exp_items is not None:
            self._replace_experience(cand.fld_id, exp_items)
        if edu_items is not None:
            self._replace_education(cand.fld_id, edu_items)
        self.db.commit()
        self.db.refresh(cand)
        try:
            from app.features.search.embedding_sync import refresh_candidate_search_embedding

            refresh_candidate_search_embedding(self.db, cand.fld_id)
        except Exception as exc:
            logger.warning("Embedding refresh after candidate update failed: %s", exc)
        return cand

    def delete(self, cand: Candidate) -> None:
        cand.fld_is_deleted = True
        cand.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()

    def save_resume_and_parse(
        self,
        candidate_id,
        filename: str,
        content_type: str,
        file_bytes: bytes,
    ) -> CandidateDocument:
        STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
        # Store resumes under uploads/candidate-resumes.
        docs_dir = STORAGE_ROOT / "candidate-resumes"
        docs_dir.mkdir(parents=True, exist_ok=True)

        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        safe_name = filename.replace("\\", "_").replace("/", "_")
        storage_path = docs_dir / f"{candidate_id}_{ts}_{safe_name}"
        storage_path.write_bytes(file_bytes)

        text = ""
        suffix = storage_path.suffix.lower()
        if suffix == ".pdf":
            text = extract_text_from_pdf(storage_path)
        elif suffix in {".docx"}:
            text = extract_text_from_docx(storage_path)
        else:
            # allow plain text fallback
            try:
                text = file_bytes.decode("utf-8", errors="ignore")
            except Exception:
                text = ""

        fields = parse_resume_text(text) if text else {}
        summary = self._generate_candidate_summary(text, fields)
        if summary:
            fields["summary"] = summary

        now = datetime.now(timezone.utc)
        doc = CandidateDocument(
            fld_candidate_id=candidate_id,
            fld_document_type="Resume",
            fld_file_url=str(storage_path),
            fld_version=1,
            fld_extracted_text=text or None,
            fld_extracted_fields_json=fields if fields else None,
            fld_embedding=None,
            fld_is_deleted=False,
            fld_created_at=now,
            fld_updated_at=now,
        )
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)

        try:
            from app.features.search.embedding_sync import refresh_candidate_search_embedding, refresh_resume_document_embedding

            refresh_resume_document_embedding(self.db, doc)
            refresh_candidate_search_embedding(self.db, candidate_id)
        except Exception as exc:
            logger.warning("Embedding refresh after resume failed: %s", exc)

        # light enrichment: fill missing candidate fields if empty
        cand = self.get(candidate_id)
        if cand:
            changed = False
            if not cand.fld_email and fields.get("email"):
                cand.fld_email = fields["email"]
                changed = True
            if not cand.fld_phone and fields.get("phone"):
                cand.fld_phone = fields["phone"]
                changed = True
            if (not cand.fld_first_name and not cand.fld_last_name) and fields.get("name"):
                parts = str(fields["name"]).strip().split()
                if parts:
                    cand.fld_first_name = parts[0]
                    cand.fld_last_name = " ".join(parts[1:]) if len(parts) > 1 else None
                    changed = True
            if fields.get("summary"):
                cand.fld_summary = str(fields["summary"]).strip()
                changed = True
            if changed:
                cand.fld_updated_at = datetime.now(timezone.utc)
                self.db.commit()

        return doc

    def parse_resume_bytes(self, filename: str, file_bytes: bytes) -> dict:
        """
        Parse resume bytes without persisting document.
        Used for resume-first UX (extract -> prefill form -> user confirms -> upload/save).
        """
        suffix = Path(filename).suffix.lower()
        tmp_dir = STORAGE_ROOT / "tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tmp_path = tmp_dir / f"parse_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}_{filename.replace('/', '_').replace(chr(92), '_')}"
        tmp_path.write_bytes(file_bytes)
        try:
            text = ""
            if suffix == ".pdf":
                text = extract_text_from_pdf(tmp_path)
            elif suffix == ".docx":
                text = extract_text_from_docx(tmp_path)
            else:
                try:
                    text = file_bytes.decode("utf-8", errors="ignore")
                except Exception:
                    text = ""
            if not text:
                return {}
            fields = parse_resume_text(text)
            summary = self._generate_candidate_summary(text, fields)
            if summary:
                fields["summary"] = summary
            return fields
        finally:
            try:
                tmp_path.unlink(missing_ok=True)  # py3.12+
            except Exception:
                pass

    def _fallback_summary(self, text: str, fields: dict) -> str:
        skills = [str(s).strip() for s in (fields.get("skills") or []) if str(s).strip()]
        exp_count = len(fields.get("experience") or [])
        edu_count = len(fields.get("education") or [])
        lines = [ln.strip() for ln in (text or "").splitlines() if ln.strip()]
        context = " ".join(lines[:12])
        skill_text = ", ".join(skills[:8]) if skills else "core engineering and delivery skills"
        summary = (
            f"The candidate demonstrates practical experience across modern IT and IT-enabled services workstreams, "
            f"with exposure to {skill_text}. Their background indicates hands-on contribution across delivery cycles, "
            f"including requirements understanding, implementation, and collaboration with cross-functional stakeholders. "
            f"The resume suggests {exp_count} highlighted experience segment(s) and {edu_count} education record(s), "
            f"reflecting a structured and consistent career progression. "
            f"They appear suitable for technology service environments that require reliability, communication, and "
            f"continuous learning while supporting business and client outcomes. "
            f"{context[:280]}"
        )
        words = summary.split()
        if len(words) < 100:
            summary += (
                " The profile also reflects ownership mindset, adaptability to changing priorities, and ability to "
                "work with distributed teams while maintaining quality and timeline expectations in service-driven "
                "engagements."
            )
            words = summary.split()
        if len(words) > 200:
            summary = " ".join(words[:200])
        return summary.strip()

    def _generate_candidate_summary(self, text: str, fields: dict) -> str | None:
        key = settings.gemini_api_key.strip()
        if not text.strip():
            return None
        if not key:
            return self._fallback_summary(text, fields)
        prompt = (
            "Generate a professional candidate summary between 100 and 200 words. "
            "Focus on IT/ITES profile, skills, experience, and value to employers. "
            "Do not use bullet points. Return plain text only.\n\n"
            f"Parsed fields: {json.dumps(fields, ensure_ascii=False)}\n\n"
            f"Resume text excerpt:\n{text[:6000]}"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 420},
        }
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{settings.gemini_model}:generateContent?key={key}"
        )
        req = urlrequest.Request(
            endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlrequest.urlopen(req, timeout=settings.gemini_timeout_seconds) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            parts = (((payload.get("candidates") or [{}])[0].get("content") or {}).get("parts") or [])
            text_out = " ".join(str(p.get("text") or "").strip() for p in parts).strip()
            if not text_out:
                return self._fallback_summary(text, fields)
            words = text_out.split()
            if len(words) < 100:
                return self._fallback_summary(text, fields)
            if len(words) > 200:
                text_out = " ".join(words[:200])
            return text_out
        except Exception as exc:
            logger.warning("Gemini summary generation failed: %s", exc)
            return self._fallback_summary(text, fields)

    def list_resumes(self, candidate_id) -> list[CandidateDocument]:
        return (
            self.db.query(CandidateDocument)
            .filter(
                CandidateDocument.fld_candidate_id == candidate_id,
                CandidateDocument.fld_is_deleted.is_(False),
            )
            .order_by(CandidateDocument.fld_created_at.desc())
            .all()
        )

    def get_resume(self, candidate_id, document_id) -> CandidateDocument | None:
        return (
            self.db.query(CandidateDocument)
            .filter(
                CandidateDocument.fld_id == document_id,
                CandidateDocument.fld_candidate_id == candidate_id,
                CandidateDocument.fld_is_deleted.is_(False),
            )
            .first()
        )

    def create_resume_download_token(self, candidate_id, document_id) -> str:
        now = datetime.now(timezone.utc)
        exp = now + timedelta(minutes=settings.download_token_minutes)
        payload = {
            "sub": "candidate_resume_download",
            "cid": str(candidate_id),
            "did": str(document_id),
            "iat": int(now.timestamp()),
            "exp": int(exp.timestamp()),
        }
        return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")

    def parse_resume_download_token(self, token: str) -> tuple[str, str]:
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
        except JWTError as exc:
            raise ValueError("Invalid or expired download token") from exc
        if payload.get("sub") != "candidate_resume_download":
            raise ValueError("Invalid download token")
        candidate_id = str(payload.get("cid") or "").strip()
        document_id = str(payload.get("did") or "").strip()
        if not candidate_id or not document_id:
            raise ValueError("Invalid download token")
        return candidate_id, document_id

    def save_profile_image(self, candidate: Candidate, filename: str, file_bytes: bytes, ext: str) -> Candidate:
        uploads_dir = Path(os.getcwd()) / "uploads" / "candidates" / str(candidate.fld_id)
        uploads_dir.mkdir(parents=True, exist_ok=True)
        safe_name = filename.replace("\\", "_").replace("/", "_")
        stem = Path(safe_name).stem or "photo"
        storage_name = f"{secrets.token_hex(8)}_{stem}{ext}"
        abs_path = uploads_dir / storage_name
        abs_path.write_bytes(file_bytes)
        candidate.fld_profile_image = f"/uploads/candidates/{candidate.fld_id}/{storage_name}"
        candidate.fld_updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(candidate)
        return candidate

    def _to_date(self, iso: str | date | None) -> date | None:
        if not iso:
            return None
        if isinstance(iso, date):
            return iso
        try:
            return date.fromisoformat(iso)
        except Exception:
            return None

    def _to_str(self, value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    def _sanitize_skill_items(self, items: list[dict]) -> list[dict]:
        cleaned: list[dict] = []
        for it in items or []:
            skill_name = self._to_str(it.get("fld_skill_name"))
            exp_years = it.get("fld_experience_years")
            proficiency = self._to_str(it.get("fld_proficiency"))
            if not any([skill_name, exp_years, proficiency]):
                continue
            cleaned.append(
                {
                    "fld_skill_name": skill_name,
                    "fld_experience_years": exp_years,
                    "fld_proficiency": proficiency,
                }
            )
        return cleaned

    def _sanitize_experience_items(self, items: list[dict]) -> list[dict]:
        cleaned: list[dict] = []
        for it in items or []:
            company = self._to_str(it.get("fld_company_name"))
            designation = self._to_str(it.get("fld_designation"))
            start_date = self._to_date(it.get("fld_start_date"))
            end_date = self._to_date(it.get("fld_end_date"))
            responsibilities = self._to_str(it.get("fld_responsibilities"))
            if not any([company, designation, start_date, end_date, responsibilities]):
                continue
            cleaned.append(
                {
                    "fld_company_name": company,
                    "fld_designation": designation,
                    "fld_start_date": start_date,
                    "fld_end_date": end_date,
                    "fld_responsibilities": responsibilities,
                }
            )
        return cleaned

    def _sanitize_education_items(self, items: list[dict]) -> list[dict]:
        cleaned: list[dict] = []
        for it in items or []:
            degree = self._to_str(it.get("fld_degree"))
            institution = self._to_str(it.get("fld_institution"))
            year_of_passing = it.get("fld_year_of_passing")
            if isinstance(year_of_passing, str):
                year_text = year_of_passing.strip()
                year_of_passing = int(year_text) if year_text.isdigit() else None
            if not any([degree, institution, year_of_passing]):
                continue
            cleaned.append(
                {
                    "fld_degree": degree,
                    "fld_institution": institution,
                    "fld_year_of_passing": year_of_passing,
                }
            )
        return cleaned

    def _replace_skills(self, candidate_id, items: list[dict]) -> None:
        items = self._sanitize_skill_items(items)
        self.db.query(CandidateSkill).filter(CandidateSkill.fld_candidate_id == candidate_id).delete()
        now = datetime.now(timezone.utc)
        for it in items:
            self.db.add(
                CandidateSkill(
                    fld_candidate_id=candidate_id,
                    fld_skill_name=it.get("fld_skill_name"),
                    fld_experience_years=it.get("fld_experience_years"),
                    fld_proficiency=it.get("fld_proficiency"),
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )

    def _replace_experience(self, candidate_id, items: list[dict]) -> None:
        items = self._sanitize_experience_items(items)
        self.db.query(CandidateExperience).filter(
            CandidateExperience.fld_candidate_id == candidate_id
        ).delete()
        now = datetime.now(timezone.utc)
        for it in items:
            self.db.add(
                CandidateExperience(
                    fld_candidate_id=candidate_id,
                    fld_company_name=it.get("fld_company_name"),
                    fld_designation=it.get("fld_designation"),
                    fld_start_date=it.get("fld_start_date"),
                    fld_end_date=it.get("fld_end_date"),
                    fld_responsibilities=it.get("fld_responsibilities"),
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )

    def _replace_education(self, candidate_id, items: list[dict]) -> None:
        items = self._sanitize_education_items(items)
        self.db.query(CandidateEducation).filter(
            CandidateEducation.fld_candidate_id == candidate_id
        ).delete()
        now = datetime.now(timezone.utc)
        for it in items:
            self.db.add(
                CandidateEducation(
                    fld_candidate_id=candidate_id,
                    fld_degree=it.get("fld_degree"),
                    fld_institution=it.get("fld_institution"),
                    fld_year_of_passing=it.get("fld_year_of_passing"),
                    fld_is_deleted=False,
                    fld_created_at=now,
                    fld_updated_at=now,
                )
            )

