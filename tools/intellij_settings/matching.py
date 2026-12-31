"""Helpers for finding the single element that matches an identity."""

from lxml import etree

from intellij_settings.errors import SettingsError


def at_most_one(matches: list[etree._Element], kind: str, identity: str) -> etree._Element | None:
    if len(matches) > 1:
        raise SettingsError(f"ambiguous {kind} for {identity} (found {len(matches)})")
    return matches[0] if matches else None
