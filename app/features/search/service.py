from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import exists, func, or_, select, text
from sqlalchemy.orm import Session, joinedload

from app.features.candidates.models import Candidate, CandidateDocument, CandidateSkill
from app.features.users.models import City
from app.features.candidates.schemas import CandidateOut
from app.features.search.embeddings import cosine_similarity, embed_text, parse_embedding_literal
from app.features.search.schemas import (
    CandidateSearchHit,
    CandidateSearchRequest,
    CandidateSearchResponse,
    ScoreBreakdown,
    SearchHighlights,
    SearchFilters,
)


def _dialect_name(db: Session) -> str:
    return db.get_bind().dialect.name


def _tokenize(q: str | None) -> list[str]:
    if not q:
        return []
    return [t for t in re.split(r"[^\w+#.]+", q.lower()) if len(t) >= 2]


def _total_pages(total: int, page_size: int) -> int:
    if page_size <= 0:
        return 1
    return max(1, (total + page_size - 1) // page_size)


def _apply_filters(qb, filters: SearchFilters, dialect: str):
    if filters.experience_min is not None:
        qb = qb.filter(Candidate.fld_total_experience >= filters.experience_min)
    if filters.experience_max is not None:
        qb = qb.filter(Candidate.fld_total_experience <= filters.experience_max)
    if filters.location:
        loc = f"%{filters.location.lower()}%"
        qb = qb.filter(func.lower(func.coalesce(Candidate.fld_current_location, "")).like(loc))
    if filters.notice_period_max is not None:
        qb = qb.filter(
            or_(
                Candidate.fld_notice_period.is_(None),
                Candidate.fld_notice_period <= filters.notice_period_max,
            )
        )
    if filters.current_company:
        cc = f"%{filters.current_company.lower()}%"
        qb = qb.filter(func.lower(func.coalesce(Candidate.fld_current_company, "")).like(cc))
    if filters.status:
        qb = qb.filter(func.lower(func.coalesce(Candidate.fld_status, "")) == filters.status.lower())
    if filters.expected_ctc_min is not None:
        qb = qb.filter(Candidate.fld_expected_ctc >= filters.expected_ctc_min)
    if filters.expected_ctc_max is not None:
        qb = qb.filter(Candidate.fld_expected_ctc <= filters.expected_ctc_max)
    if filters.created_from is not None:
        start_dt = datetime.combine(filters.created_from, datetime.min.time(), tzinfo=timezone.utc)
        qb = qb.filter(Candidate.fld_created_at >= start_dt)
    if filters.created_to is not None:
        end_dt = datetime.combine(filters.created_to, datetime.max.time(), tzinfo=timezone.utc)
        qb = qb.filter(Candidate.fld_created_at <= end_dt)

    for skill in filters.skills_all or []:
        sk = f"%{skill.lower()}%"
        sub = exists(
            select(1)
            .select_from(CandidateSkill)
            .where(
                CandidateSkill.fld_candidate_id == Candidate.fld_id,
                CandidateSkill.fld_is_deleted.is_(False),
                func.lower(func.coalesce(CandidateSkill.fld_skill_name, "")).like(sk),
            )
        )
        qb = qb.filter(sub)

    if filters.skills_or:
        ors = []
        for skill in filters.skills_or:
            sk = f"%{skill.lower()}%"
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
        qb = qb.filter(or_(*ors))

    return qb


def _query_text_filter(qb, query: str | None, dialect: str):
    if not query or not query.strip():
        return qb
    q = query.strip()
    like = f"%{q.lower()}%"
    full_name = func.lower(
        func.trim(func.coalesce(Candidate.fld_first_name, "") + " " + func.coalesce(Candidate.fld_last_name, ""))
    )
    resume_like = exists(
        select(1)
        .select_from(CandidateDocument)
        .where(
            CandidateDocument.fld_candidate_id == Candidate.fld_id,
            CandidateDocument.fld_is_deleted.is_(False),
            func.lower(func.coalesce(CandidateDocument.fld_extracted_text, "")).like(like),
        )
    )
    if dialect == "postgresql":
        fts = text(
            """
            EXISTS (
              SELECT 1 FROM tbl_candidate_documents d
              WHERE d.fld_candidate_id = tbl_candidates.fld_id
                AND d.fld_is_deleted = false
                AND d.fld_extracted_tsv @@ plainto_tsquery('english', :fts_q)
            )
            """
        ).bindparams(fts_q=q)
        qb = qb.filter(
            or_(
                full_name.like(like),
                func.lower(func.coalesce(Candidate.fld_email, "")).like(like),
                func.lower(func.coalesce(Candidate.fld_current_designation, "")).like(like),
                func.lower(func.coalesce(Candidate.fld_summary, "")).like(like),
                resume_like,
                fts,
            )
        )
    else:
        qb = qb.filter(
            or_(
                full_name.like(like),
                func.lower(func.coalesce(Candidate.fld_email, "")).like(like),
                func.lower(func.coalesce(Candidate.fld_current_designation, "")).like(like),
                func.lower(func.coalesce(Candidate.fld_summary, "")).like(like),
                resume_like,
            )
        )
    return qb


def _load_resume_text(db: Session, candidate_ids: list[Any]) -> dict[Any, str]:
    if not candidate_ids:
        return {}
    rows = (
        db.query(CandidateDocument.fld_candidate_id, CandidateDocument.fld_extracted_text)
        .filter(
            CandidateDocument.fld_candidate_id.in_(candidate_ids),
            CandidateDocument.fld_is_deleted.is_(False),
        )
        .all()
    )
    out: dict[Any, list[str]] = {}
    for cid, txt in rows:
        if not txt:
            continue
        out.setdefault(cid, []).append(txt)
    return {k: "\n".join(v)[:12000] for k, v in out.items()}


def _load_skills_map(db: Session, candidate_ids: list[Any]) -> dict[Any, list[str]]:
    if not candidate_ids:
        return {}
    rows = (
        db.query(CandidateSkill.fld_candidate_id, CandidateSkill.fld_skill_name)
        .filter(
            CandidateSkill.fld_candidate_id.in_(candidate_ids),
            CandidateSkill.fld_is_deleted.is_(False),
        )
        .all()
    )
    out: dict[Any, list[str]] = {}
    for cid, name in rows:
        if not name:
            continue
        out.setdefault(cid, []).append(str(name).strip())
    return out


def _keyword_score(
    cand: Candidate,
    tokens: list[str],
    resume_blob: str,
    skill_names: list[str],
) -> tuple[float, list[str]]:
    if not tokens:
        return 50.0, []
    hay = " ".join(
        [
            (cand.fld_first_name or ""),
            (cand.fld_last_name or ""),
            (cand.fld_current_designation or ""),
            (cand.fld_current_company or ""),
            (cand.fld_summary or ""),
            " ".join(skill_names),
            resume_blob,
        ]
    ).lower()
    matched: list[str] = []
    hits = 0
    for t in tokens:
        if t in hay:
            hits += 1
            matched.append(t)
    # partial skill / designation match (substring)
    for t in tokens:
        if len(t) >= 3 and t not in matched:
            for part in hay.split():
                if t in part or part.startswith(t):
                    hits += 1
                    matched.append(t)
                    break
    score = min(100.0, (hits / max(1, len(tokens))) * 100)
    return score, list(dict.fromkeys(matched))


def _breakdown(
    cand: Candidate,
    filters: SearchFilters,
    tokens: list[str],
    skill_names: list[str],
    kw: float,
    ai: float,
    mode: str,
) -> ScoreBreakdown:
    # experience
    exp = 70.0
    if cand.fld_total_experience is not None:
        te = float(cand.fld_total_experience)
        if filters.experience_min is not None and filters.experience_max is not None:
            if filters.experience_min <= te <= filters.experience_max:
                exp = 100.0
            else:
                mid = (filters.experience_min + filters.experience_max) / 2
                dist = abs(te - mid)
                exp = max(0.0, 100.0 - dist * 15)
        else:
            exp = 85.0

    loc = 70.0
    if filters.location:
        cl = (cand.fld_current_location or "").lower()
        if filters.location.lower() in cl:
            loc = 100.0
        else:
            loc = 40.0
    else:
        loc = 80.0

    sk = 60.0
    if tokens:
        sn = [s.lower() for s in skill_names]
        hit = sum(1 for t in tokens if any(t in s for s in sn))
        sk = min(100.0, (hit / max(1, len(tokens))) * 100)
    elif skill_names:
        sk = 75.0

    # recency from updated_at
    rec = 70.0
    if cand.fld_updated_at:
        days = (datetime.now(timezone.utc) - cand.fld_updated_at).days
        rec = max(40.0, 100.0 - min(60, days))

    ai_pct = max(0.0, min(100.0, (ai + 1) * 50))
    if mode == "keyword":
        final_ai = 0.0
        final_kw = kw
    elif mode == "ai":
        final_ai = ai_pct
        final_kw = 0.0
    else:
        final_ai = ai_pct
        final_kw = kw

    return ScoreBreakdown(
        skill=round(sk, 2),
        experience=round(exp, 2),
        location=round(loc, 2),
        recency=round(rec, 2),
        keyword=round(final_kw, 2),
        ai=round(final_ai, 2),
    )


def _final_score(mode: str, kw: float, ai: float) -> float:
    ai_pct = max(0.0, min(100.0, (ai + 1) * 50))  # cosine -1..1 -> 0..100
    if mode == "keyword":
        return round(kw, 2)
    if mode == "ai":
        return round(ai_pct, 2)
    return round(0.5 * kw + 0.5 * ai_pct, 2)


def _highlight_resume(query: str | None, resume: str) -> str | None:
    if not resume or not query:
        return (resume[:280] + "…") if resume else None
    low = resume.lower()
    q = query.strip().lower()
    idx = low.find(q[: min(len(q), 40)]) if q else -1
    if idx < 0:
        for t in _tokenize(query)[:3]:
            idx = low.find(t)
            if idx >= 0:
                break
    if idx < 0:
        return resume[:280] + ("…" if len(resume) > 280 else "")
    start = max(0, idx - 60)
    chunk = resume[start : start + 240]
    return (("…" if start > 0 else "") + chunk + ("…" if start + 240 < len(resume) else "")).strip()


def search_candidates(db: Session, body: CandidateSearchRequest) -> CandidateSearchResponse:
    dialect = _dialect_name(db)
    tokens = _tokenize(body.query)
    mode = body.mode

    qb = db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False))
    qb = _apply_filters(qb, body.filters, dialect)
    if body.query and body.query.strip():
        qb = _query_text_filter(qb, body.query, dialect)

    candidates: list[Candidate] = (
        qb.options(joinedload(Candidate.skills), joinedload(Candidate.experience), joinedload(Candidate.education)).all()
    )

    ids = [c.fld_id for c in candidates]
    resume_map = _load_resume_text(db, ids)
    skills_map = _load_skills_map(db, ids)

    q_emb: list[float] = []
    if mode in ("ai", "hybrid") and body.query and body.query.strip():
        q_emb = embed_text(body.query.strip())

    scored: list[tuple[Candidate, float, ScoreBreakdown, list[str], SearchHighlights]] = []

    for cand in candidates:
        resume_blob = resume_map.get(cand.fld_id, "")
        skill_names = skills_map.get(cand.fld_id, [])
        if cand.skills:
            skill_names = list(
                dict.fromkeys([str(s.fld_skill_name or "").strip() for s in cand.skills if s.fld_skill_name])
            )

        kw, matched = _keyword_score(cand, tokens, resume_blob, skill_names)

        cand_vec = parse_embedding_literal(cand.fld_search_embedding)
        ai_sim = cosine_similarity(q_emb, cand_vec) if (q_emb and cand_vec) else 0.0

        bd = _breakdown(cand, body.filters, tokens, skill_names, kw, ai_sim, mode)
        final = _final_score(mode, kw, ai_sim)

        hl = SearchHighlights(
            designation=cand.fld_current_designation,
            company=cand.fld_current_company,
            resume_excerpt=_highlight_resume(body.query, resume_blob),
        )
        matched_skills = [s for s in skill_names if any(t in s.lower() for t in matched)]

        scored.append((cand, final, bd, matched_skills, hl))

    scored.sort(
        key=lambda x: (
            -x[1],
            -(x[0].fld_updated_at.timestamp() if x[0].fld_updated_at else 0.0),
        )
    )

    total = len(scored)
    ps = body.page_size
    page = body.page
    start = (page - 1) * ps
    slice_ = scored[start : start + ps]

    items: list[CandidateSearchHit] = []
    for cand, final, bd, mskills, hl in slice_:
        items.append(
            CandidateSearchHit(
                candidate=CandidateOut.model_validate(cand),
                match_score=final,
                score_breakdown=bd,
                matched_skills=mskills[:20],
                highlights=hl,
            )
        )

    return CandidateSearchResponse(
        items=items,
        total=total,
        page=page,
        page_size=ps,
        total_pages=_total_pages(total, ps),
    )


def suggest_values(
    db: Session,
    q: str,
    kind: str,
    limit: int = 10,
) -> list[str]:
    q = (q or "").strip().lower()
    if len(q) < 1:
        return []
    dialect = _dialect_name(db)
    lim = min(max(1, limit), 50)
    if kind == "skill":
        rows = (
            db.query(CandidateSkill.fld_skill_name)
            .filter(
                CandidateSkill.fld_is_deleted.is_(False),
                func.lower(func.coalesce(CandidateSkill.fld_skill_name, "")).like(f"%{q}%"),
            )
            .distinct()
            .limit(lim * 3)
            .all()
        )
        out = [str(r[0]).strip() for r in rows if r[0]]
        return list(dict.fromkeys(out))[:lim]
    if kind == "title":
        rows = (
            db.query(Candidate.fld_current_designation)
            .filter(
                Candidate.fld_is_deleted.is_(False),
                func.lower(func.coalesce(Candidate.fld_current_designation, "")).like(f"%{q}%"),
            )
            .distinct()
            .limit(lim * 3)
            .all()
        )
        out = [str(r[0]).strip() for r in rows if r[0]]
        return list(dict.fromkeys(out))[:lim]
    if kind == "location":
        rows = (
            db.query(Candidate.fld_current_location)
            .filter(
                Candidate.fld_is_deleted.is_(False),
                func.lower(func.coalesce(Candidate.fld_current_location, "")).like(f"%{q}%"),
            )
            .distinct()
            .limit(lim * 2)
            .all()
        )
        out = [str(r[0]).strip() for r in rows if r[0]]
        crows = (
            db.query(City.fld_city_name)
            .filter(
                City.fld_is_active.is_(True),
                City.fld_is_deleted.is_(False),
                func.lower(City.fld_city_name).like(f"%{q}%"),
            )
            .order_by(City.fld_city_name.asc())
            .limit(lim * 2)
            .all()
        )
        out.extend(str(r[0]).strip() for r in crows if r[0])
        return list(dict.fromkeys(out))[:lim]
    return []


def find_duplicates(
    db: Session,
    email: str | None,
    phone: str | None,
    exclude_candidate_id: str | None = None,
) -> list[Candidate]:
    qb = db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False))
    if exclude_candidate_id:
        qb = qb.filter(Candidate.fld_id != exclude_candidate_id)
    conds = []
    if email and email.strip():
        conds.append(func.lower(func.trim(Candidate.fld_email)) == email.strip().lower())
    if phone and phone.strip():
        digits = re.sub(r"\D+", "", phone)
        if len(digits) >= 8:
            conds.append(func.replace(func.replace(func.coalesce(Candidate.fld_phone, ""), "-", ""), " ", "").like(f"%{digits}%"))
    if not conds:
        return []
    return qb.filter(or_(*conds)).limit(25).all()
