from __future__ import annotations

from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.features.candidates.models import Candidate
from app.features.interviews.schemas import InterviewCreate, InterviewUpdate
from app.features.interviews.service import InterviewService
from app.features.jobs.interview_levels import (
    merge_submission_interview_levels,
    upsert_submission_level_state,
)
from app.features.jobs.models import CandidateSubmission, Job
from app.features.jobs.service import JobService
from app.shared.db import Base


JOB_LEVELS_RAW = '[{"id":"L1","name":"L1"},{"id":"L2","name":"L2"},{"id":"L3","name":"L3"},{"id":"L4","name":"L4"}]'


def _build_session():
    # Minimal FK targets needed by the imported models in these tests.
    if "tbl_users" not in Base.metadata.tables:
        sa.Table("tbl_users", Base.metadata, sa.Column("fld_id", sa.Uuid, primary_key=True))
    if "tbl_companies" not in Base.metadata.tables:
        sa.Table("tbl_companies", Base.metadata, sa.Column("fld_id", sa.Uuid, primary_key=True))

    engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return Session()


def _seed_job_and_candidate(db):
    job = Job(
        fld_job_title="Senior Java Developer",
        fld_job_code="JID-1001",
        fld_interview_levels=JOB_LEVELS_RAW,
        fld_status="Open",
        fld_is_deleted=False,
    )
    candidate = Candidate(
        fld_first_name="Yasar",
        fld_last_name="B",
        fld_email="yasar@example.com",
        fld_is_deleted=False,
    )
    db.add_all([job, candidate])
    db.commit()
    db.refresh(job)
    db.refresh(candidate)
    return job, candidate


def _stub_side_effects(monkeypatch):
    monkeypatch.setattr(
        "app.features.jobs.realtime.board_ws_hub.broadcast_sync",
        lambda *args, **kwargs: None,
    )
    monkeypatch.setattr(
        JobService,
        "board_stages",
        lambda *args, **kwargs: ["Sourced", "Screened", "In Progress", "Hold", "Offered", "Onboarded", "Drop"],
    )
    monkeypatch.setattr(JobService, "record_stage_changed_activity", lambda *args, **kwargs: None)
    monkeypatch.setattr(JobService, "_notify_candidate_progress", lambda *args, **kwargs: None)
    monkeypatch.setattr(InterviewService, "_emit_interview_notifications", lambda *args, **kwargs: None)


def test_create_interview_writes_submission_feedback_for_new_submission(monkeypatch):
    db = _build_session()
    _stub_side_effects(monkeypatch)
    job, candidate = _seed_job_and_candidate(db)

    svc = InterviewService(db)
    svc.create(
        InterviewCreate(
            fld_job_id=job.fld_id,
            fld_candidate_id=candidate.fld_id,
            fld_interviewer_name="Annie",
            fld_scheduled_at=datetime.now(timezone.utc),
            fld_duration_minutes=60,
            fld_interview_type="L2",
            fld_mode="Video",
            fld_status="Scheduled",
        )
    )

    sub = JobService(db)._find_submission(job.fld_id, candidate.fld_id)
    assert sub is not None

    levels = merge_submission_interview_levels(job.fld_interview_levels, sub.fld_feedback)
    assert len(levels) == 4
    assert levels[1]["level"] == "L2"
    assert levels[1]["status"] == "Scheduled"
    assert levels[1]["interviewer_name"] == "Annie"


def test_schedule_next_round_updates_assigned_job_progress(monkeypatch):
    db = _build_session()
    _stub_side_effects(monkeypatch)
    job, candidate = _seed_job_and_candidate(db)

    feedback = upsert_submission_level_state(
        None,
        "L1",
        {"status": "Completed", "result": "Pass"},
        job.fld_interview_levels,
    )
    db.add(
        CandidateSubmission(
            fld_candidate_id=candidate.fld_id,
            fld_job_id=job.fld_id,
            fld_status="In Progress",
            fld_feedback=feedback,
            fld_is_deleted=False,
        )
    )
    db.commit()

    svc = InterviewService(db)
    svc.create(
        InterviewCreate(
            fld_job_id=job.fld_id,
            fld_candidate_id=candidate.fld_id,
            fld_interviewer_name="Sudhakar",
            fld_scheduled_at=datetime.now(timezone.utc),
            fld_duration_minutes=45,
            fld_interview_type="L2",
            fld_mode="Video",
            fld_status="Scheduled",
        )
    )

    assigned_jobs, total = JobService(db).list_candidate_assigned_jobs(str(candidate.fld_id))
    assert total == 1
    assert assigned_jobs[0]["current_level"] == "L2"
    assert assigned_jobs[0]["levels_completed"] == 1
    assert assigned_jobs[0]["levels_total"] == 4


def test_create_interview_without_level_does_not_corrupt_feedback(monkeypatch):
    db = _build_session()
    _stub_side_effects(monkeypatch)
    job, candidate = _seed_job_and_candidate(db)

    feedback = upsert_submission_level_state(
        None,
        "L1",
        {"status": "Completed", "result": "Pass"},
        job.fld_interview_levels,
    )
    db.add(
        CandidateSubmission(
            fld_candidate_id=candidate.fld_id,
            fld_job_id=job.fld_id,
            fld_status="In Progress",
            fld_feedback=feedback,
            fld_is_deleted=False,
        )
    )
    db.commit()

    svc = InterviewService(db)
    svc.create(
        InterviewCreate(
            fld_job_id=job.fld_id,
            fld_candidate_id=candidate.fld_id,
            fld_interviewer_name="No Level",
            fld_scheduled_at=datetime.now(timezone.utc),
            fld_duration_minutes=30,
            fld_mode="Video",
            fld_status="Scheduled",
        )
    )

    sub = JobService(db)._find_submission(job.fld_id, candidate.fld_id)
    levels = merge_submission_interview_levels(job.fld_interview_levels, sub.fld_feedback)
    assert levels[0]["status"] == "Completed"
    assert levels[0]["result"] == "Pass"
    assert levels[1]["status"] == "Pending"


def test_update_interview_keeps_submission_feedback_in_sync(monkeypatch):
    db = _build_session()
    _stub_side_effects(monkeypatch)
    job, candidate = _seed_job_and_candidate(db)

    svc = InterviewService(db)
    interview = svc.create(
        InterviewCreate(
            fld_job_id=job.fld_id,
            fld_candidate_id=candidate.fld_id,
            fld_interviewer_name="Round Owner",
            fld_scheduled_at=datetime.now(timezone.utc),
            fld_duration_minutes=60,
            fld_interview_type="L1",
            fld_mode="Video",
            fld_status="Scheduled",
        )
    )

    svc.update(
        str(interview.fld_id),
        InterviewUpdate(
            fld_status="Completed",
            fld_result="Pass",
            fld_feedback="Strong round",
        ),
    )

    assigned_jobs, total = JobService(db).list_candidate_assigned_jobs(str(candidate.fld_id))
    assert total == 1
    assert assigned_jobs[0]["levels_completed"] == 1
    assert assigned_jobs[0]["current_level"] == "L2"
    assert assigned_jobs[0]["interview_levels"][0]["status"] == "Completed"
    assert assigned_jobs[0]["interview_levels"][0]["result"] == "Pass"
