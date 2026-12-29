class ApplicationError(Exception):
    """Base class for expected application-level errors."""

    def __init__(self, *, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class ResourceNotFoundError(ApplicationError):
    """Raised when a requested resource does not exist."""

    def __init__(self, resource: str) -> None:
        # fmt: off
        super().__init__(
            code="RESOURCE_NOT_FOUND",
            message=f"The requested {resource} was not found."
        )
        # fmt: on
