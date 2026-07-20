import asyncio

import httpx
import pytest

from integrations.remoteok.client import RemoteOKClient
from integrations.remoteok.exceptions import (
    RemoteOKAPIError,
    RemoteOKRateLimit,
    RemoteOKTimeout,
    RemoteOKUnavailable,
)


def run(coroutine: object) -> object:
    """Run an async client operation without requiring pytest-asyncio."""
    return asyncio.run(coroutine)


def test_fetch_jobs_returns_raw_json_and_sets_user_agent() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url == httpx.URL("https://remoteok.com/api")
        assert request.headers["User-Agent"] == "CareerPilotAI/0.1"
        return httpx.Response(200, json=[{"legal": "terms"}, {"id": 1}])

    client = RemoteOKClient(transport=httpx.MockTransport(handler))

    assert run(client.fetch_jobs(query="python", limit=10)) == [
        {"legal": "terms"},
        {"id": 1},
    ]


def test_fetch_jobs_returns_empty_feed() -> None:
    client = RemoteOKClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=[]))
    )

    assert run(client.fetch_jobs()) == []


@pytest.mark.parametrize(
    ("status_code", "exception_type"),
    [
        (429, RemoteOKRateLimit),
        (500, RemoteOKAPIError),
    ],
)
def test_fetch_jobs_translates_http_failures(
    status_code: int,
    exception_type: type[Exception],
) -> None:
    client = RemoteOKClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(status_code, request=request)
        )
    )

    with pytest.raises(exception_type):
        run(client.fetch_jobs())


def test_fetch_jobs_translates_timeout() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    client = RemoteOKClient(transport=httpx.MockTransport(handler))

    with pytest.raises(RemoteOKTimeout):
        run(client.fetch_jobs())


def test_fetch_jobs_translates_network_failure() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = RemoteOKClient(transport=httpx.MockTransport(handler))

    with pytest.raises(RemoteOKUnavailable):
        run(client.fetch_jobs())


def test_fetch_jobs_translates_invalid_json() -> None:
    client = RemoteOKClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, content=b"not-json", request=request)
        )
    )

    with pytest.raises(RemoteOKAPIError):
        run(client.fetch_jobs())
