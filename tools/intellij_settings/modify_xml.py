"""Entry point for modify scripts: read XML from stdin, modify it, write it to stdout."""

import io
import sys
from collections.abc import Callable
from typing import BinaryIO

from lxml import etree

from intellij_settings.document import Document
from intellij_settings.errors import SettingsError


def modify_and_write_settings(modifier: Callable[[Document], None]) -> None:
    try:
        document = load(sys.stdin.buffer)
        modifier(document)
        document.write(sys.stdout.buffer)
    except SettingsError as error:
        print(f"IntelliJ settings modify: {error}", file=sys.stderr)
        raise SystemExit(1) from None


def load(stream: BinaryIO) -> Document:
    content = stream.read()
    if not content.strip():
        content = b"<application/>"

    tree = parse_xml(content)
    if tree.getroot().tag != "application":
        raise SettingsError("expected <application> root element")
    return Document(tree)


def parse_xml(content: bytes) -> etree._ElementTree:
    try:
        return etree.parse(io.BytesIO(content), parser=xml_parser())
    except etree.XMLSyntaxError as error:
        raise SettingsError(f"input is not well-formed XML: {error}") from error


def xml_parser() -> etree.XMLParser:
    return etree.XMLParser(
        load_dtd=False,
        no_network=True,
        resolve_entities=False,
    )
