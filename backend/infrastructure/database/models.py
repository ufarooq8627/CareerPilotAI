"""Import database models so Alembic can discover Base metadata."""

from domains.jobs.models import Job


__all__ = ["Job"]
