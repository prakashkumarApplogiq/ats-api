from __future__ import annotations

import json
from typing import Any


def _norm_key(value: str | None) -> str:
    return (value or "").strip().lower()


def parse_job_level_definitions(raw: str | None) -> list[dict[str, str]]:
    """Parse job.fld_interview_levels into ordered level definitions."""
    if not raw or not str(raw).strip():
        return []
    text = str(raw).strip()
    try:
        data = json.loads(text)
        if isinstance(data, list):
            out: list[dict[str, str]] = []
            for i, item in enumerate(data):
                if isinstance(item, str):
                    name = item.strip()
                    if name:
                        out.append({"id": f"L{i + 1}", "name": name, "level": name})
                elif isinstance(item, dict):
                    name = str(item.get("name") or item.get("fld_stage_name") or "").strip()
                    level_id = str(item.get("id") or item.get("level") or f"L{i + 1}").strip()
                    if name or level_id:
                        out.append({"id": level_id or f"L{i + 1}", "name": name or level_id, "level": name or level_id})
            return out
    except json.JSONDecodeError:
        pass
    return [
        {"id": f"L{i + 1}", "name": part.strip(), "level": part.strip()}
        for i, part in enumerate(text.split(","))
        if part.strip()
    ]


def parse_submission_level_states(feedback: str | None) -> dict[str, dict[str, Any]]:
    """Parse submission.fld_feedback JSON keyed by level name/id."""
    if not feedback or not str(feedback).strip():
        return {}
    try:
        data = json.loads(feedback)
    except json.JSONDecodeError:
        return {}
    if not isinstance(data, dict):
        return {}
    levels = data.get("levels")
    if not isinstance(levels, list):
        return {}
    by_key: dict[str, dict[str, Any]] = {}
    for item in levels:
        if not isinstance(item, dict):
            continue
        key = _norm_key(str(item.get("level") or item.get("id") or item.get("name") or ""))
        if key:
            by_key[key] = item
    return by_key


def enrich_levels_from_interviews(
    db: Any,
    job_id: Any,
    candidate_id: Any,
    levels: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Fill missing level fields from matching interview rows."""
    if not job_id or not candidate_id or not levels:
        return levels
    from app.features.interviews.models import Interview

    rows = (
        db.query(Interview)
        .filter(
            Interview.fld_job_id == job_id,
            Interview.fld_candidate_id == candidate_id,
        )
        .all()
    )
    by_type = {_norm_key(r.fld_interview_type): r for r in rows if r.fld_interview_type}
    out: list[dict[str, Any]] = []
    for level in levels:
        lv = dict(level)
        inv = by_type.get(_norm_key(str(lv.get("level") or "")))
        if not inv:
            out.append(lv)
            continue
        if not lv.get("interviewer_name") and inv.fld_interviewer_name:
            lv["interviewer_name"] = inv.fld_interviewer_name
        st = (str(lv.get("status") or "")).strip().lower()
        legacy = st in {"", "pending", "passed", "rejected", "on hold", "fail"}
        if legacy and inv.fld_status:
            lv["status"] = inv.fld_status
        if not lv.get("result") and inv.fld_result:
            lv["result"] = inv.fld_result
        if not lv.get("feedback") and inv.fld_feedback:
            lv["feedback"] = inv.fld_feedback
        out.append(lv)
    return out


def merge_submission_interview_levels(
    job_levels_raw: str | None,
    submission_feedback: str | None,
) -> list[dict[str, Any]]:
    """Build full interview level list for a submission from job defs + saved feedback."""
    defs = parse_job_level_definitions(job_levels_raw)
    if not defs:
        defs = [{"id": "L1", "name": "L1", "level": "L1"}]
    states = parse_submission_level_states(submission_feedback)
    merged: list[dict[str, Any]] = []
    for d in defs:
        level_name = d.get("level") or d.get("name") or d["id"]
        st = (
            states.get(_norm_key(level_name))
            or states.get(_norm_key(d.get("id")))
            or states.get(_norm_key(d.get("name")))
            or {}
        )
        merged.append(
            {
                "id": d.get("id"),
                "level": level_name,
                "status": st.get("status") or "Pending",
                "interviewer_name": st.get("interviewer_name"),
                "rating": st.get("rating"),
                "result": st.get("result"),
                "feedback": st.get("feedback"),
            }
        )
    return merged


def upsert_submission_level_state(
    feedback: str | None,
    level_key: str,
    patch: dict[str, Any],
    job_levels_raw: str | None,
) -> str:
    """Merge one level update into submission feedback JSON."""
    states = parse_submission_level_states(feedback)
    key = _norm_key(level_key)
    if not key:
        raise ValueError("level is required")
    current = dict(states.get(key) or {})
    current["level"] = level_key
    for field in ("status", "interviewer_name", "rating", "result", "feedback"):
        if field in patch:
            current[field] = patch[field]
    states[key] = current

    # Preserve job level order in stored array
    defs = parse_job_level_definitions(job_levels_raw)
    ordered_keys = [_norm_key(d.get("level") or d.get("name") or d["id"]) for d in defs]
    if key not in ordered_keys:
        ordered_keys.append(key)

    levels_out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for k in ordered_keys:
        if k in states and k not in seen:
            levels_out.append(states[k])
            seen.add(k)
    for k, item in states.items():
        if k not in seen:
            levels_out.append(item)
    return json.dumps({"levels": levels_out})
