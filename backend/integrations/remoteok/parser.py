from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from common.logging.logger import get_logger
from domains.jobs.schemas import JobPosting
from integrations.remoteok.exceptions import RemoteOKParseError


logger = get_logger("integrations.remoteok.parser")


class RemoteOKParser:
    """Convert RemoteOK feed records into validated job-posting models."""

    def parse_jobs(self, payload: object) -> list[JobPosting]:
        """Parse valid job records and skip malformed individual entries."""
        if not isinstance(payload, list):
            logger.error(
                "remoteok_parse_failed",
                extra={"reason": "top_level_payload_is_not_a_list"},
            )
            raise RemoteOKParseError("RemoteOK returned an unsupported payload.")

        jobs: list[JobPosting] = []
        skipped_entries = 0

        for entry_index, entry in enumerate(payload):
            if self._is_metadata_record(entry):
                continue

            try:
                jobs.append(self._parse_job(entry))
            except (TypeError, ValueError, ValidationError) as error:
                skipped_entries += 1
                logger.warning(
                    "remoteok_job_skipped",
                    extra={
                        "entry_index": entry_index,
                        "error_type": type(error).__name__,
                    },
                )

        logger.info(
            "remoteok_parse_completed",
            extra={"valid_jobs": len(jobs), "skipped_entries": skipped_entries},
        )
        return jobs

    def _parse_job(self, entry: object) -> JobPosting:
        if not isinstance(entry, dict):
            raise ValueError("Job entry must be an object.")

        job_id = self._required_identifier(entry.get("id") or entry.get("slug"))
        title = self._required_text(entry.get("position"), "position")
        company = self._required_text(entry.get("company"), "company")
        description = self._required_text(entry.get("description"), "description")
        url = self._required_text(entry.get("url") or entry.get("apply_url"), "url")

        return JobPosting(
            id=job_id,
            title=title,
            company=company,
            location=self._optional_text(entry.get("location")),
            description=description,
            url=url,
            posted_at=self._posted_at(entry),
            tags=self._tags(entry.get("tags")),
        )

    @staticmethod
    def _is_metadata_record(entry: object) -> bool:
        return isinstance(entry, dict) and "legal" in entry and "position" not in entry

    @staticmethod
    def _optional_text(value: object) -> str | None:
        if not isinstance(value, str):
            return None

        normalized_value = value.strip()
        return normalized_value or None

    def _required_text(self, value: object, field_name: str) -> str:
        normalized_value = self._optional_text(value)
        if normalized_value is None:
            raise ValueError(f"Missing required field: {field_name}.")
        return normalized_value

    @staticmethod
    def _required_identifier(value: object) -> str:
        if value is None or isinstance(value, bool):
            raise ValueError("Missing required field: id.")

        normalized_value = str(value).strip()
        if not normalized_value:
            raise ValueError("Missing required field: id.")
        return normalized_value

    def _posted_at(self, entry: dict[str, Any]) -> datetime:
        epoch = entry.get("epoch")
        if epoch is not None and not isinstance(epoch, bool):
            try:
                return datetime.fromtimestamp(float(epoch), tz=timezone.utc)
            except (OSError, OverflowError, TypeError, ValueError):
                pass

        date_value = self._optional_text(entry.get("date"))
        if date_value is None:
            raise ValueError("Missing valid posting date.")

        try:
            posted_at = datetime.fromisoformat(date_value.replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("Invalid posting date.") from error

        if posted_at.tzinfo is None:
            return posted_at.replace(tzinfo=timezone.utc)
        return posted_at.astimezone(timezone.utc)

    def _tags(self, value: object) -> list[str]:
        raw_tags = [value] if isinstance(value, str) else value
        if not isinstance(raw_tags, list):
            return []

        return [tag.strip() for tag in raw_tags if isinstance(tag, str) and tag.strip()]
