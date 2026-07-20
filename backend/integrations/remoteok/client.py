from typing import Any

import httpx

from common.logging.logger import get_logger
from integrations.remoteok.exceptions import (
    RemoteOKAPIError,
    RemoteOKRateLimit,
    RemoteOKTimeout,
    RemoteOKUnavailable,
)


logger = get_logger("integrations.remoteok.client")


class RemoteOKClient:
    """Integration boundary for the RemoteOK job source."""

    base_url = "https://remoteok.com/api"
    timeout_seconds = 10.0
    user_agent = "CareerPilotAI/0.1"

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport

    async def fetch_jobs(self, query: str = "", limit: int = 10) -> Any:
        """Fetch the unfiltered RemoteOK feed as decoded JSON."""
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": self.user_agent},
                transport=self._transport,
            ) as client:
                response = await client.get(self.base_url)
        except httpx.TimeoutException as error:
            logger.warning(
                "remoteok_request_timed_out",
                extra={"query": query, "limit": limit},
            )
            raise RemoteOKTimeout("RemoteOK did not respond in time.") from error
        except httpx.RequestError as error:
            logger.warning(
                "remoteok_request_unavailable",
                extra={"query": query, "limit": limit},
            )
            raise RemoteOKUnavailable("RemoteOK could not be reached.") from error

        if response.status_code == httpx.codes.TOO_MANY_REQUESTS:
            logger.warning(
                "remoteok_request_rate_limited",
                extra={"query": query, "limit": limit},
            )
            raise RemoteOKRateLimit("RemoteOK temporarily rate limited requests.")

        if not response.is_success:
            logger.warning(
                "remoteok_request_failed",
                extra={"status_code": response.status_code, "query": query, "limit": limit},
            )
            raise RemoteOKAPIError("RemoteOK returned an unsuccessful response.")

        try:
            return response.json()
        except ValueError as error:
            logger.warning(
                "remoteok_invalid_json",
                extra={"query": query, "limit": limit},
            )
            raise RemoteOKAPIError("RemoteOK returned invalid JSON.") from error
