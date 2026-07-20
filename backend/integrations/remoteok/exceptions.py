class RemoteOKError(Exception):
    """Base exception for failures communicating with or parsing RemoteOK."""


class RemoteOKAPIError(RemoteOKError):
    """RemoteOK returned an unsuccessful response or invalid JSON."""


class RemoteOKTimeout(RemoteOKError):
    """RemoteOK did not respond before the configured timeout."""


class RemoteOKRateLimit(RemoteOKError):
    """RemoteOK rejected the request because of rate limiting."""


class RemoteOKParseError(RemoteOKError):
    """RemoteOK returned a payload with an unsupported top-level structure."""


class RemoteOKUnavailable(RemoteOKError):
    """RemoteOK could not be reached due to a network failure."""
