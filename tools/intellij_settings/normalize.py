"""Textconv entry point: normalize IntelliJ settings XML so `chezmoi diff` ignores noise."""

import sys
from pathlib import Path

from lxml import etree

from intellij_settings.errors import SettingsError
from intellij_settings.modify_xml import parse_xml, xml_parser


def normalize_and_write_settings() -> None:
    try:
        document = parse_xml(sys.stdin.buffer.read())
        reject_entity_references(document)
        stylesheet_path = Path(__file__).with_name("normalize.xsl")
        stylesheet = etree.parse(str(stylesheet_path), parser=xml_parser())
        transform = etree.XSLT(
            stylesheet,
            access_control=etree.XSLTAccessControl.DENY_ALL,
        )
        transform(document).write_output(sys.stdout.buffer)
    except (SettingsError, OSError, etree.XSLTParseError, etree.XSLTApplyError) as error:
        print(f"IntelliJ XML normalization: {error}", file=sys.stderr)
        raise SystemExit(1) from None


def reject_entity_references(document: etree._ElementTree) -> None:
    # The stylesheet would silently drop unresolved entity references.
    if any(True for _ in document.iter(etree.Entity)):
        raise SettingsError("entity references are not supported")


if __name__ == "__main__":
    normalize_and_write_settings()
