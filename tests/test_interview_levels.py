from app.features.jobs.interview_levels import (
    merge_submission_interview_levels,
    parse_job_level_definitions,
    upsert_submission_level_state,
)


def test_parse_job_level_definitions_json():
    raw = '[{"id":"L1","name":"HR Screen"},{"id":"L2","name":"Technical"}]'
    defs = parse_job_level_definitions(raw)
    assert len(defs) == 2
    assert defs[0]["level"] == "HR Screen"
    assert defs[1]["level"] == "Technical"


def test_merge_all_job_levels_with_defaults():
    job_raw = '[{"id":"L1","name":"L1"},{"id":"L2","name":"L2"},{"id":"L3","name":"L3"},{"id":"L4","name":"L4"}]'
    feedback = '{"levels":[{"level":"L2","status":"Scheduled","interviewer_name":"Alex"}]}'
    merged = merge_submission_interview_levels(job_raw, feedback)
    assert len(merged) == 4
    assert merged[0]["level"] == "L1"
    assert merged[0]["status"] == "Pending"
    assert merged[1]["status"] == "Scheduled"
    assert merged[1]["interviewer_name"] == "Alex"


def test_upsert_submission_level_state():
    job_raw = '[{"id":"L1","name":"Round 1"},{"id":"L2","name":"Round 2"}]'
    updated = upsert_submission_level_state(
        None,
        "Round 2",
        {"status": "Passed", "rating": 4.5},
        job_raw,
    )
    merged = merge_submission_interview_levels(job_raw, updated)
    assert len(merged) == 2
    assert merged[1]["status"] == "Passed"
    assert merged[1]["rating"] == 4.5
