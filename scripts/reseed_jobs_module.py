from __future__ import annotations

from app.shared.db import SessionLocal
from app.features.jobs.models import (
    CandidateSubmission,
    JobActivity,
    JobDocument,
    JobNote,
    JobStage,
    JobTag,
    JobTagMapping,
)


def run() -> None:
    db = SessionLocal()
    try:
        db.query(JobTagMapping).delete()
        db.query(JobTag).delete()
        db.query(CandidateSubmission).delete()
        db.query(JobActivity).delete()
        db.query(JobNote).delete()
        db.query(JobDocument).delete()
        db.query(JobStage).delete()
        db.commit()
        print("Job module dependent tables cleared. Run alembic upgrade head to reseed baseline sample data.")
    finally:
        db.close()


if __name__ == "__main__":
    run()
