"""Shared pytest options for the test suite."""

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-golden",
        action="store_true",
        help="Rewrite tests/golden/**/*.expected.xml from current output; review the git diff.",
    )
