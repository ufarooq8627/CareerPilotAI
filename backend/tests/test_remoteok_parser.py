from datetime import datetime, timezone

import pytest

from integrations.remoteok.exceptions import RemoteOKParseError
from integrations.remoteok.parser import RemoteOKParser


VALID_JOB = {
    "id": 42,
    "position": "Senior Python Engineer",
    "company": "CareerPilot",
    "location": " Remote ",
    "description": "Build reliable job-search software.",
    "url": "https://remoteok.com/remote-jobs/42",
    "epoch": 1_700_000_000,
    "tags": ["Python", "FastAPI", ""],
}


def test_parser_skips_metadata_and_malformed_jobs() -> None:
    jobs = RemoteOKParser().parse_jobs(
        [
            {"legal": "terms"},
            VALID_JOB,
            {"id": "bad", "position": "Missing required fields"},
            "not-a-job",
        ]
    )

    assert len(jobs) == 1
    assert jobs[0].id == "42"
    assert jobs[0].title == "Senior Python Engineer"
    assert jobs[0].location == "Remote"
    assert jobs[0].tags == ["Python", "FastAPI"]
    assert jobs[0].posted_at == datetime.fromtimestamp(1_700_000_000, tz=timezone.utc)


def test_parser_uses_apply_url_and_iso_date_for_missing_optional_fields() -> None:
    job = {
        "slug": "fallback-id",
        "position": "Data Scientist",
        "company": "Example Co",
        "description": "Analyze data.",
        "apply_url": "https://example.com/jobs/data-scientist",
        "date": "2026-07-20T10:00:00Z",
    }

    jobs = RemoteOKParser().parse_jobs([job])

    assert jobs[0].id == "fallback-id"
    assert jobs[0].location is None
    assert jobs[0].tags == []
    assert str(jobs[0].url) == "https://example.com/jobs/data-scientist"
    assert jobs[0].posted_at == datetime(2026, 7, 20, 10, 0, tzinfo=timezone.utc)


def test_parser_rejects_invalid_top_level_payload() -> None:
    with pytest.raises(RemoteOKParseError):
        RemoteOKParser().parse_jobs({"jobs": []})
