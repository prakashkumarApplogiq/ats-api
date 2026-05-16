from __future__ import annotations

import logging

from sqlalchemy.orm import Session

from app.features.candidates.models import Candidate, CandidateDocument, CandidateSkill
from app.features.search.embeddings import embed_text, embedding_to_literal

logger = logging.getLogger(__name__)


def build_candidate_embed_text(cand: Candidate, skills: list[CandidateSkill] | None = None) -> str:
    parts: list[str] = []
    parts.append(f"{cand.fld_first_name or ''} {cand.fld_last_name or ''}".strip())
    if cand.fld_current_designation:
        parts.append(str(cand.fld_current_designation))
    if cand.fld_current_company:
        parts.append(str(cand.fld_current_company))
    if cand.fld_summary:
        parts.append(str(cand.fld_summary)[:4000])
    if skills:
        names = [str(s.fld_skill_name or "").strip() for s in skills if (s.fld_skill_name or "").strip()]
        if names:
            parts.append("Skills: " + ", ".join(names[:80]))
    return "\n".join(p for p in parts if p).strip()


def refresh_candidate_search_embedding(db: Session, candidate_id) -> None:
    cand = (
        db.query(Candidate)
        .filter(Candidate.fld_id == candidate_id, Candidate.fld_is_deleted.is_(False))
        .first()
    )
    if not cand:
        return
    skills = (
        db.query(CandidateSkill)
        .filter(CandidateSkill.fld_candidate_id == candidate_id, CandidateSkill.fld_is_deleted.is_(False))
        .all()
    )
    text = build_candidate_embed_text(cand, skills)
    vec = embed_text(text) if text else []
    cand.fld_search_embedding = embedding_to_literal(vec) if vec else None
    db.add(cand)
    db.commit()


def refresh_resume_document_embedding(db: Session, doc: CandidateDocument) -> None:
    raw = (doc.fld_extracted_text or "").strip()
    if not raw:
        doc.fld_embedding = None
        db.add(doc)
        db.commit()
        return
    vec = embed_text(raw[:8000])
    doc.fld_embedding = embedding_to_literal(vec) if vec else None
    db.add(doc)
    db.commit()
