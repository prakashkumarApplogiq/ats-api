from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import require_roles
from app.features.audit.service import AuditService
from app.features.candidates.models import Candidate, CandidateDocument, CandidateSkill
from app.features.candidates.schemas import CandidateOut
from app.features.jobs.models import Job
from app.features.search.boolean_query import parse_boolean_query
from app.features.search.schemas import (
    BooleanSearchRequest,
    BooleanSearchResponse,
    MatchRequest,
    MatchResponse,
    MatchResult,
)
from app.features.search.service import _apply_filters, _dialect_name, _total_pages, suggest_values
from app.shared.db import get_db

try:
    from cachetools import TTLCache

    _suggest_cache: TTLCache[tuple[str, str], list[str]] = TTLCache(maxsize=4000, ttl=60)
except ImportError:
    _suggest_cache = None  # type: ignore[assignment]


router = APIRouter()


@router.get("/suggest")
def search_suggest(
    q: str = Query(default="", max_length=120),
    suggest_type: str = Query(default="skill", alias="type"),
    db: Session = Depends(get_db),
    _user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    st = suggest_type if suggest_type in ("skill", "title", "location") else "skill"
    key = (st, (q or "").strip().lower())
    if _suggest_cache is not None and key in _suggest_cache:
        return {"items": _suggest_cache[key]}
    items = suggest_values(db, q, st, 10)
    if _suggest_cache is not None and key[1]:
        _suggest_cache[key] = items
    return {"items": items}


@router.post("/boolean", response_model=BooleanSearchResponse)
def boolean_search(
    body: BooleanSearchRequest,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    try:
        ast = parse_boolean_query(body.query)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    dialect = _dialect_name(db)
    qb = db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False))
    qb = _apply_filters(qb, body.filters, dialect)
    candidates = qb.all()
    hits: list[Candidate] = []

    for c in candidates:
        # Skill-based boolean search (token match).
        skills = (
            db.query(CandidateSkill)
            .filter(CandidateSkill.fld_candidate_id == c.fld_id, CandidateSkill.fld_is_deleted.is_(False))
            .all()
        )
        tokens = {str(s.fld_skill_name or "").strip().lower() for s in skills if (s.fld_skill_name or "").strip()}

        # Keep a small fallback token set from core profile fields.
        # (This avoids returning empty results for candidates without skills yet.)
        for v in [c.fld_first_name, c.fld_last_name, c.fld_email, c.fld_phone, c.fld_current_location]:
            if v:
                tokens.add(str(v).strip().lower())

        docs = (
            db.query(CandidateDocument)
            .filter(CandidateDocument.fld_candidate_id == c.fld_id, CandidateDocument.fld_is_deleted.is_(False))
            .all()
        )
        for d in docs:
            txt = (d.fld_extracted_text or "").lower()
            for w in txt.replace("/", " ").replace("-", " ").split():
                if len(w) >= 2:
                    tokens.add(w)

        if ast.eval_tokens(tokens):
            hits.append(c)

    total = len(hits)
    ps = body.page_size
    page = body.page
    start = (page - 1) * ps
    page_slice = hits[start : start + ps]

    audit = AuditService(db)
    audit.write(
        actor_email=getattr(user, "fld_email", "") or "",
        action="search",
        entity="candidate_search",
        entity_id="",
        before={"query": body.query, "filters": body.filters.model_dump(mode="json")},
        after={"total": total, "page": page, "page_size": ps},
    )

    items = [CandidateOut.model_validate(x) for x in page_slice]
    return BooleanSearchResponse(
        items=items,
        total=total,
        page=page,
        page_size=ps,
        total_pages=_total_pages(total, ps),
    )


@router.post("/match", response_model=MatchResponse)
def ai_match(
    body: MatchRequest,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "Recruiter", "Manager")),
):
    job = db.query(Job).filter(Job.fld_id == body.job_id, Job.fld_is_deleted.is_(False)).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # MVP scoring: keyword overlap between job title/company/location and resume text.
    job_text = (
        f"{job.fld_job_title or ''} {job.fld_required_skills or ''} "
        f"{job.fld_location or ''} {job.fld_employment_type or ''}"
    ).lower()
    job_terms = {t for t in job_text.replace("/", " ").replace("-", " ").split() if len(t) >= 3}

    results: list[MatchResult] = []
    for c in db.query(Candidate).filter(Candidate.fld_is_deleted.is_(False)).all():
        docs = db.query(CandidateDocument).filter(CandidateDocument.fld_candidate_id == c.fld_id).all()
        resume_bits = [(d.fld_extracted_text or "") for d in docs]
        combined = (" ".join(resume_bits) + " " + f"{c.fld_first_name or ''} {c.fld_last_name or ''} {c.fld_email or ''} {c.fld_phone or ''} {c.fld_current_location or ''}").lower()
        terms = {t for t in combined.replace("/", " ").replace("-", " ").split() if len(t) >= 3}

        overlap = job_terms.intersection(terms)
        score = (len(overlap) / max(1, len(job_terms))) * 100.0

        if score > 0:
            results.append(
                MatchResult(
                    candidate=CandidateOut.model_validate(c),
                    score=round(score, 2),
                    highlights=sorted(list(overlap))[:8],
                )
            )

    results.sort(key=lambda x: x.score, reverse=True)

    audit = AuditService(db)
    audit.write(
        actor_email=getattr(user, "fld_email", "") or "",
        action="match",
        entity="job_match",
        entity_id=str(job.fld_id),
        before={},
        after={"total": len(results)},
    )

    return MatchResponse(job_id=str(job.fld_id), items=results[:50])

