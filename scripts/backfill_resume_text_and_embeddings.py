"""
Re-parse resume files on disk and populate fld_extracted_text / embeddings.

Usage (from ats-api directory):
  venv\\Scripts\\python.exe -m scripts.backfill_resume_text_and_embeddings
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure app package is importable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy.orm import Session  # noqa: E402

from app.features.candidates.models import CandidateDocument  # noqa: E402
from app.features.candidates.resume_parser import (  # noqa: E402
    extract_text_from_docx,
    extract_text_from_pdf,
    parse_resume_text,
)
from app.shared.db import SessionLocal  # noqa: E402


def main() -> None:
    db: Session = SessionLocal()
    try:
        docs = db.query(CandidateDocument).filter(CandidateDocument.fld_is_deleted.is_(False)).all()
        for d in docs:
            path = Path(d.fld_file_url or "")
            if not path.is_file():
                continue
            text = ""
            suf = path.suffix.lower()
            if suf == ".pdf":
                text = extract_text_from_pdf(path)
            elif suf == ".docx":
                text = extract_text_from_docx(path)
            else:
                try:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    text = ""
            fields = parse_resume_text(text) if text else {}
            d.fld_extracted_text = text or None
            d.fld_extracted_fields_json = fields if fields else None
            db.add(d)
        db.commit()
        print(f"Updated {len(docs)} document(s). Run embedding refresh via API or embed script separately.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
