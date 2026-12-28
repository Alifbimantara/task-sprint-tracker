"""Domain-specific exception hierarchy."""


class DomainError(Exception):
    """Base exception for all domain rule violations."""


class ValidationError(DomainError):
    """Raised when input data violates domain invariants."""


class EntityNotFoundError(DomainError):
    """Raised when a requested domain entity does not exist."""


class DuplicateEntityError(DomainError):
    """Raised when attempting to create an entity with an existing identifier."""


class InvalidStateTransitionError(DomainError):
    """Raised when an entity state transition is not permitted."""


class SprintCapacityExceededError(DomainError):
    """Raised when adding a task exceeds the sprint story point capacity."""
