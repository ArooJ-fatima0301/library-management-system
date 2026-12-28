"""Exceptions callers can handle without knowing the implementation details."""


class BookNotAvailableError(Exception):
    """An issue request reached a book with no available copies."""


class ConfigurationError(Exception):
    """An existing settings file could not supply a valid policy."""


class StorageError(Exception):
    """A library persistence operation failed."""


class StorageLoadError(StorageError):
    """Stored records could not be read or reconstructed safely."""


class StorageSaveError(StorageError):
    """A save failed and the session must stop."""
