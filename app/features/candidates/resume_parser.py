from __future__ import annotations

import re
from pathlib import Path
from datetime import date

from docx import Document
from pypdf import PdfReader


EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.IGNORECASE)
# Candidate phone: prefer explicit +country or 10+ digit sequences.
PHONE_CAND_RE = re.compile(r"(\+?\d[\d\-\s\(\)]{8,}\d)")

# Loose heading detection (PDF text is often inconsistent)
HEADING_RE = re.compile(
    r"^[A-Z][A-Z\s&/]+$|^(SUMMARY|SKILLS|TECHNICAL SKI?LLS|SKILLS SUMMARY|SKILLS & INTERESTS|WORK EXPERIENCE|EXPERIENCE|PROFESSIONAL EXPERIENCE|EDUCATION|PROJECTS)$",
    re.IGNORECASE,
)
DATE_RANGE_RE = re.compile(
    r"(?P<start>(\d{2}/\d{4}|\d{4}|\w+\s+\d{4}))\s*[–\-toTO]+\s*(?P<end>(\d{2}/\d{4}|\d{4}|\w+\s+\d{4}|present|current))",
    re.IGNORECASE,
)
MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}

# Common tech keyword hints (helps extract skills from free text lists)
TECH_HINT_RE = re.compile(
    r"\b(swift|swiftui|uikit|xcode|cocoapods|core\s*data|coredata|realm|mvvm|mvc|rest\s*api|restapi|graphql|flutter|dart|ios|objective\s*-?\s*c|kotlin|react|typescript|javascript|\.net|c#|sql\s*server|sql|mysql|php|codeigniter|cakephp|python|pyspark|spark|databricks|gcp|aws|azure|bigquery|snowflake|kafka|etl|elt|docker|jenkins|tableau|power\s*bi|mongodb|delta\s*lake|lakehouse)\b",
    re.IGNORECASE,
)

EXPERIENCE_HEADINGS = {
    "experience",
    "work experience",
    "professional experience",
    "work history",
    "employment history",
    "career history",
}

NOT_NAME_HEADINGS = {
    "summary",
    "skills",
    "experience",
    "education",
    "professional summary",
    "work history",
    "work experience",
    "professional experience",
    "employment history",
    "career history",
    "objective",
    "profile",
    "projects",
    "certifications",
}

NAME_RE = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,48}$")


def extract_text_from_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    parts: list[str] = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()


def extract_text_from_docx(path: Path) -> str:
    doc = Document(str(path))
    parts = [p.text for p in doc.paragraphs if p.text]
    return "\n".join(parts).strip()


def _norm_line(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())


def _looks_like_heading(line: str) -> bool:
    t = _norm_line(line)
    if not t:
        return False
    if HEADING_RE.match(t):
        return True
    # common headings with mixed case
    low = t.lower()
    return low in {
        "skills",
        "technical skills",
        "technical skils",
        "skills summary",
        "skills & interests",
        "work experience",
        "professional experience",
        "work history",
        "employment history",
        "career history",
        "experience",
        "education",
        "professional summary",
    }


def _parse_month_year(s: str) -> date | None:
    t = _norm_line(s).lower()
    if not t:
        return None
    if t in {"present", "current"}:
        return None
    # MM/YYYY
    m = re.match(r"^(?P<mm>\d{1,2})/(?P<yyyy>\d{4})$", t)
    if m:
        mm = int(m.group("mm"))
        yyyy = int(m.group("yyyy"))
        if 1 <= mm <= 12:
            return date(yyyy, mm, 1)
    # YYYY
    m = re.match(r"^(?P<yyyy>\d{4})$", t)
    if m:
        return date(int(m.group("yyyy")), 1, 1)
    # Month YYYY
    m = re.match(r"^(?P<mon>[a-z]+)\s+(?P<yyyy>\d{4})$", t)
    if m and m.group("mon") in MONTHS:
        return date(int(m.group("yyyy")), MONTHS[m.group("mon")], 1)
    return None


def _looks_like_person_name(line: str) -> bool:
    t = _norm_line(line)
    if not t or len(t) > 50:
        return False
    low = t.lower()
    if low in NOT_NAME_HEADINGS:
        return False
    if EMAIL_RE.search(t) or PHONE_CAND_RE.search(t):
        return False
    if _looks_like_heading(t):
        return False
    words = t.split()
    if len(words) < 2 or len(words) > 5:
        return False
    if not NAME_RE.match(t):
        return False
    if re.search(r"\b(project|designed|implemented|engineer|developer|platform|pipeline)\b", low):
        return False
    return True


def _extract_name(lines: list[str], email: str, phone: str) -> str:
    norm_lines = [_norm_line(l) for l in lines if _norm_line(l)]

    # Prefer line adjacent to email or phone anywhere in document
    for i, ln in enumerate(norm_lines):
        if email and email.lower() in ln.lower():
            for j in (i - 1, i + 1):
                if 0 <= j < len(norm_lines) and _looks_like_person_name(norm_lines[j]):
                    return norm_lines[j]
        if phone and phone in ln:
            for j in (i - 1, i + 1):
                if 0 <= j < len(norm_lines) and _looks_like_person_name(norm_lines[j]):
                    return norm_lines[j]

    for ln in norm_lines:
        if _looks_like_person_name(ln):
            return ln

    # Last resort: first short non-heading line
    for ln in norm_lines:
        if len(ln) <= 60 and ln.lower() not in NOT_NAME_HEADINGS and not _looks_like_heading(ln):
            if not EMAIL_RE.search(ln) and not ln.startswith("●"):
                return ln
    return ""


def _extract_phone_from_text(text: str) -> str:
    lines_for_phone = [l for l in (text or "").splitlines()]
    candidates: list[str] = []
    for raw_line in lines_for_phone:
        ln = _norm_line(raw_line)
        low = ln.lower()
        if not ln:
            continue
        if "http" in low or "apps.apple.com" in low:
            continue
        if any(k in low for k in ["contact", "phone", "mobile", "|", "+91", "+1"]):
            candidates.extend(PHONE_CAND_RE.findall(ln))
    if not candidates:
        for raw_line in lines_for_phone:
            ln = _norm_line(raw_line)
            if not ln:
                continue
            if "http" in ln.lower() or "apps.apple.com" in ln.lower():
                continue
            candidates.extend(PHONE_CAND_RE.findall(ln))

    best = None
    best_score = -1
    for m in candidates:
        raw = _norm_line(m)
        if "apps.apple.com" in raw.lower():
            continue
        digits = re.sub(r"\D", "", raw)
        if len(digits) > 15:
            digits = digits[-12:]
            raw = f"+{digits}" if raw.strip().startswith("+") else digits
        if len(digits) < 10:
            continue
        score = len(digits)
        if raw.strip().startswith("+"):
            score += 5
        if score > best_score:
            best_score = score
            best = raw
    return best or ""


def _extract_bullet_skills(lines: list[str]) -> list[str]:
    skills: list[str] = []
    verb_re = re.compile(
        r"\b(designed|implemented|developed|built|collaborated|managed|migrated|optimized|integrated|delivered|supported)\b",
        re.IGNORECASE,
    )
    for raw in lines:
        ln = _norm_line(raw)
        if not ln:
            continue
        if ln.startswith("●") or ln.endswith("●") or "\t●" in raw:
            ln2 = ln.lstrip("●*- \t").strip()
            if not ln2 or len(ln2) > 100:
                continue
            if verb_re.search(ln2):
                continue
            if re.search(r"\b(private limited|pvt ltd|project:)\b", ln2, re.IGNORECASE):
                continue
            parts = [p.strip() for p in re.split(r"[\t,|/]", ln2) if p.strip()]
            for p in parts:
                if len(p) <= 80 and (TECH_HINT_RE.search(p) or len(p.split()) <= 6):
                    skills.append(p)
        elif "\t" in ln and len(ln) < 90 and not verb_re.search(ln):
            parts = [p.strip() for p in ln.split("\t") if p.strip()]
            for p in parts:
                p2 = p.lstrip("● ").strip()
                if p2 and len(p2) <= 80 and not verb_re.search(p2):
                    skills.append(p2)
    return skills


def _section_lines(lines: list[str], start_idx: int) -> list[str]:
    out: list[str] = []
    for j in range(start_idx, len(lines)):
        ln = _norm_line(lines[j])
        if not ln:
            # allow a single blank line inside a section
            if out and (len(out) == 0 or out[-1] != ""):
                out.append("")
            continue
        if _looks_like_heading(ln) and out:
            break
        out.append(ln)
    # trim trailing blanks
    while out and out[-1] == "":
        out.pop()
    return out


def _extract_skills(lines: list[str]) -> list[str]:
    # Find the first skills-ish heading and parse following lines until next heading.
    skills: list[str] = []
    for i, raw in enumerate(lines):
        t = _norm_line(raw)
        if not t:
            continue
        low = t.lower()
        if low in {"skills", "technical skills", "technical skils", "skills summary", "skills & interests"}:
            sec = _section_lines(lines, i + 1)
            # Parse lines like "iOS Development: Swift, UIKit" or bullets "• Swift Programming"
            for ln in sec:
                if not ln or len(ln) > 220:
                    continue
                if _looks_like_heading(ln):
                    break
                ln2 = ln.lstrip("•*- ").strip()
                # Drop clearly non-skill chatter lines
                if re.search(r"\b(developed|designed|collaborated|implemented|contributed|managed|project)\b", ln2, re.IGNORECASE):
                    continue
                if re.search(r"\b(private limited|pvt ltd|limited|company)\b", ln2, re.IGNORECASE):
                    continue
                if ":" in ln2:
                    _, rhs = ln2.split(":", 1)
                    parts = [p.strip() for p in re.split(r"[,|/]", rhs) if p.strip()]
                    skills.extend(parts)
                else:
                    # comma separated line
                    parts = [p.strip() for p in re.split(r"[,|/]", ln2) if p.strip()]
                    if len(parts) > 1:
                        skills.extend(parts)
                    else:
                        # single token/phrase
                        skills.append(ln2)
            break

    if not skills:
        skills.extend(_extract_bullet_skills(lines))

    # Fallback: scan for tech-heavy comma-separated lines anywhere (many resumes have skills lists without headings),
    # or when we found a section but filtered out noisy lines.
    if not skills:
        for raw in lines:
            ln = _norm_line(raw)
            if not ln or len(ln) > 260:
                continue
            if "http" in ln.lower() or "apps.apple.com" in ln.lower():
                continue
            if ln.count(",") >= 2 and TECH_HINT_RE.search(ln):
                parts = [p.strip() for p in re.split(r"[,|/]", ln) if p.strip()]
                skills.extend(parts)

    # normalize + de-dup
    normed: list[str] = []
    seen: set[str] = set()
    for s in skills:
        ss = _norm_line(s)
        if not ss:
            continue
        # Drop headings accidentally captured
        if ss.strip().lower() in {"education", "experience", "work experience", "projects", "summary"}:
            continue
        # Keep it skill-like: must contain a letter or common symbols
        if not re.search(r"[A-Za-z#\\.]", ss):
            continue
        key = ss.lower()
        if key in seen:
            continue
        seen.add(key)
        normed.append(ss)
    return normed[:60]


def _extract_skills_from_hints(text: str) -> list[str]:
    # Last-resort fallback: extract distinct keyword hits from the whole text.
    hits = {m.group(0).strip() for m in TECH_HINT_RE.finditer(text or "") if m.group(0).strip()}
    # Normalize a bit (e.g., ".NET" -> ".net")
    out: list[str] = []
    seen: set[str] = set()
    for h in sorted(hits, key=lambda x: x.lower()):
        k = h.lower()
        if k in seen:
            continue
        seen.add(k)
        out.append(h)
    return out[:40]


def _extract_experience(lines: list[str]) -> list[dict]:
    exp: list[dict] = []
    # Find experience heading
    start = -1
    for i, raw in enumerate(lines):
        t = _norm_line(raw).lower()
        if t in EXPERIENCE_HEADINGS:
            start = i + 1
            break
    if start < 0:
        return []

    sec = _section_lines(lines, start)
    # Heuristic: each block typically contains a designation/company line and a date range line.
    buf: list[str] = []
    for ln in sec + [""]:  # sentinel
        if ln == "":
            if buf:
                block = " ".join(buf)
                m = DATE_RANGE_RE.search(block)
                start_s = m.group("start") if m else ""
                end_s = m.group("end") if m else ""
                start_dt = _parse_month_year(start_s)
                end_dt = _parse_month_year(end_s)

                # Try to pick designation + company from first 2 lines if present
                # Prefer the first two lines as (designation, company) but if first line looks like a date,
                # shift to the next lines.
                designation = buf[0] if buf else ""
                company = buf[1] if len(buf) > 1 else ""
                # If the first line contains the date range and also includes role/company after it, strip the date part.
                if m and len(buf) >= 1:
                    line0 = buf[0]
                    # remove the matched date range substring from line0
                    line0_clean = _norm_line(line0.replace(m.group(0), ""))
                    if line0_clean:
                        designation = line0_clean
                        company = buf[1] if len(buf) > 1 else company
                if re.match(r"^(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec|\d{4}|\d{2}/\d{4})\b", designation.strip().lower()):
                    designation = buf[1] if len(buf) > 1 else designation
                    company = buf[2] if len(buf) > 2 else company
                # Sometimes company is embedded with dash
                if "–" in designation or "-" in designation:
                    parts = re.split(r"[–-]", designation, maxsplit=1)
                    if len(parts) == 2 and not company:
                        designation = _norm_line(parts[0])
                        company = _norm_line(parts[1])

                exp.append(
                    {
                        "fld_company_name": company or None,
                        "fld_designation": designation or None,
                        "fld_start_date": start_dt.isoformat() if start_dt else None,
                        "fld_end_date": end_dt.isoformat() if end_dt else None,
                        "fld_responsibilities": None,
                    }
                )
                buf = []
            continue

        buf.append(ln)
        # Split blocks when a new date range starts and buffer already big
        if len(buf) > 6:
            # keep the first lines; responsibilities are noisy in PDFs
            buf = buf[:6]

    # de-dup identical company+designation
    out: list[dict] = []
    seen: set[str] = set()
    for it in exp:
        key = f"{(it.get('fld_company_name') or '').lower()}|{(it.get('fld_designation') or '').lower()}|{it.get('fld_start_date') or ''}"
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out[:20]


def _extract_education(lines: list[str]) -> list[dict]:
    start = -1
    for i, raw in enumerate(lines):
        if _norm_line(raw).lower() == "education":
            start = i + 1
            break
    if start < 0:
        return []
    sec = _section_lines(lines, start)
    out: list[dict] = []
    for ln in sec:
        if not ln:
            continue
        # very light parse: "B.Tech ... 2018 – 2022" etc
        year = None
        m = re.search(r"(19\d{2}|20\d{2})", ln)
        if m:
            year = int(m.group(1))
        out.append({"fld_degree": ln[:150], "fld_institution": None, "fld_year_of_passing": year})
    return out[:10]


def parse_resume_text(text: str) -> dict:
    email = next(iter(EMAIL_RE.findall(text)), "")
    phone = _extract_phone_from_text(text)
    lines = [l for l in (text or "").splitlines()]
    name = _extract_name(lines, email, phone)

    skills = _extract_skills(lines)
    if not skills:
        skills = _extract_skills_from_hints(text)
    experience = _extract_experience(lines)
    education = _extract_education(lines)

    return {
        "email": email,
        "phone": _norm_line(phone),
        "name": name,
        "skills": skills,
        "experience": experience,
        "education": education,
    }

