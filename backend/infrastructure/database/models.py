"""Import database models so Alembic can discover Base metadata."""

from domains.jobs.models import Job  # noqa: F401
from domains.resume.models import Resume  # noqa: F401

__all__ = ["Job", "Resume"]