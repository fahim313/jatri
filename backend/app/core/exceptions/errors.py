class AppError(Exception):
    """Base exception for all application errors."""

    def __init__(self, message: str = "An application error occurred"):
        self.message = message
        super().__init__(self.message)


class NotFoundError(AppError):
    """Raised when a resource is not found."""

    def __init__(self, resource: str, key: str):
        super().__init__(f"'{resource}' not found with key '{key}'")


class ConflictError(AppError):
    """Raised when a resource conflict occurs."""

    def __init__(self, resource: str, key: str):
        super().__init__(f"Conflict with '{resource}' and key '{key}'")


class UnauthorizedError(AppError):
    """Raised when authentication is missing or invalid."""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message)


class ForbiddenError(AppError):
    """Raised when a user does not have permission."""

    def __init__(self, message: str = "Permission denied"):
        super().__init__(message)


class APIRateLimitError(AppError):
    """Raised when an API rate limit is exceeded."""

    def __init__(self, retry_after_seconds: int):
        self.retry_after_seconds = retry_after_seconds
        super().__init__("Too many requests")


class LLMUnavailableError(AppError):
    """Raised when the LLM provider is unavailable."""

    def __init__(self, message: str = "LLM provider is unavailable"):
        super().__init__(message)


class LLMRateLimitError(LLMUnavailableError):
    """Raised when the LLM provider rate limit is reached."""

    def __init__(
        self,
        retry_after_seconds: int | None = None,
        message: str = "LLM provider rate limit reached",
    ):
        super().__init__(message)
        self.retry_after_seconds = retry_after_seconds


class LLMTimeoutError(LLMUnavailableError):
    """Raised when the LLM provider request times out."""

    def __init__(self, message: str = "LLM provider request timed out"):
        super().__init__(message)


class EmbeddingUnavailableError(AppError):
    """Raised when the embedding provider is unavailable."""

    def __init__(self, message: str = "Embedding service is unavailable"):
        super().__init__(message)
