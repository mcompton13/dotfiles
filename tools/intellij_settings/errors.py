"""Errors raised while reading, modifying or normalizing IntelliJ settings XML."""


class SettingsError(Exception):
    """Raised when IntelliJ settings XML cannot be read or modified unambiguously."""
