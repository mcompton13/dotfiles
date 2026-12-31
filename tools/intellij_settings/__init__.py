"""Chezmoi modify scripts and textconv support for IntelliJ settings XML."""

from intellij_settings.document import Document
from intellij_settings.modify_xml import modify_and_write_settings

__all__ = ["Document", "modify_and_write_settings"]
