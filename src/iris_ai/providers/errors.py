"""Safe provider errors; never include credentials in messages."""


class ProviderError(RuntimeError):
    """Raised when an external model provider cannot complete a request."""
