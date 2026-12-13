#!/usr/bin/env python3
# fmt: off
#MISE description="Sync new Brave image exceptions; use --dry-run to preview"
#USAGE flag "--dry-run" help="Preview without writing"
# fmt: on
"""Merge live Brave image permissions into the curated chezmoi template.

Run through mise after quitting Brave to flush UI changes. New DNS hosts become
subdomain wildcards unless already covered; existing exact rules are preserved.
Warnings identify live child rules covered by parent wildcards. Review imported
sites before committing and pushing.
"""

import difflib
import ipaddress
import json
import os
import re
import subprocess
import sys
from pathlib import Path

WILDCARD_PREFIX = "[*.]"
WILDCARD_SUFFIX = ",*"


def main() -> None:
    if "MISE_PROJECT_ROOT" not in os.environ:
        raise ValueError("Run this script through ./mise run sync-brave-image-exceptions.")
    repo = Path(os.environ["MISE_PROJECT_ROOT"])
    template = repo / (
        "dotfiles/Library/private_Application Support/private_BraveSoftware/"
        "private_Brave-Browser/private_Default/modify_private_Preferences"
    )
    preferences = Path.home() / (
        "Library/Application Support/BraveSoftware/Brave-Browser/Default/Preferences"
    )
    original = template.read_bytes()
    source = original.decode("utf-8")
    updated = merge_allowlist(source, allowed_patterns(preferences))
    if updated == source:
        print("No changes to image exceptions.")
        return

    show_diff(template, source, updated)
    if os.environ.get("usage_dry_run", "false") == "true":
        print("Dry run only; the template was not changed.")
        return

    confirm_template_update(repo, template)
    if template.read_bytes() != original:
        raise ValueError("The template changed during sync; rerun and review the new diff.")
    template.write_bytes(updated.encode("utf-8"))
    print(f"Updated image exceptions in {template}")


def show_diff(template: Path, source: str, updated: str) -> None:
    sys.stdout.writelines(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=str(template),
            tofile=f"{template} (updated)",
        )
    )


def confirm_template_update(repo: Path, template: Path) -> None:
    status = subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain", "--", str(template)],
        check=True,
        capture_output=True,
        text=True,
    )
    if status.stdout:
        confirm_uncommitted_changes()


def confirm_uncommitted_changes() -> None:
    print(
        "The template has uncommitted changes. Add these image exceptions? [y/N] ",
        end="",
        file=sys.stderr,
        flush=True,
    )
    try:
        answer = input()
    except EOFError:
        raise ValueError("No confirmation received; the template was not changed.") from None
    if answer.lower() not in ("y", "yes"):
        raise ValueError("Cancelled; the template was not changed.")


def allowed_patterns(preferences: Path) -> set[str]:
    node = json.loads(preferences.read_text(encoding="utf-8"))
    if not isinstance(node, dict):
        raise TypeError("Expected a Brave Preferences object")
    for key in ("profile", "content_settings", "exceptions", "images"):
        node = node.get(key, {})
        if not isinstance(node, dict):
            raise TypeError(f"Expected an object at Brave preference key {key}")
    if any(not isinstance(value, dict) for value in node.values()):
        raise TypeError("Expected image exception objects")
    return {
        pattern
        for pattern, value in node.items()
        if type(value.get("setting")) is int and value["setting"] == 1
    }


def merge_allowlist(source: str, live: set[str]) -> str:
    start = "{{- $allowed_image_exceptions := list }}"
    end = "{{- range $allowed_image_exceptions }}"
    if source.count(start) != 1:
        raise ValueError("Expected one image allowlist initializer")
    before, remainder = source.split(start)
    if remainder.count(end) != 1:
        raise ValueError("Expected one image allowlist loop")
    block, after = remainder.split(end)
    curated = set()
    for line in block.splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(
            r'\{\{- \$allowed_image_exceptions := append \$allowed_image_exceptions (".*") \}\}',
            line,
        )
        if not match:
            raise ValueError("Unexpected content in the image allowlist")
        pattern = json.loads(match[1])
        if not isinstance(pattern, str):
            raise TypeError("Expected an image exception string")
        curated.add(pattern)
    entries = "\n".join(
        "{{- $allowed_image_exceptions := append $allowed_image_exceptions "
        + json.dumps(pattern, ensure_ascii=False)
        + " }}"
        for pattern in sorted(curated | new_wildcard_patterns(curated, live))
    )
    return before + start + "\n" + entries + "\n\n" + end + after


def new_wildcard_patterns(curated: set[str], live: set[str]) -> set[str]:
    candidates = {}
    for pattern in sorted(live - curated):
        domain = wildcard_domain(pattern)
        candidates[pattern] = f"{WILDCARD_PREFIX}{domain}{WILDCARD_SUFFIX}" if domain else pattern
    wildcards = {
        pattern.removeprefix(WILDCARD_PREFIX).removesuffix(WILDCARD_SUFFIX).lower(): pattern
        for pattern in sorted(curated | set(candidates.values()))
        if pattern.startswith(WILDCARD_PREFIX) and pattern.endswith(WILDCARD_SUFFIX)
    }
    additions = set()
    for child, pattern in candidates.items():
        if pattern in curated:
            continue
        domain = wildcard_domain(pattern)
        parent = covering_parent(domain, wildcards) if domain else None
        if parent:
            print(
                f"Warning: live image exception {json.dumps(child)} is superseded "
                f"by parent wildcard {json.dumps(parent)}; skipping addition.",
                file=sys.stderr,
            )
            continue
        additions.add(pattern)
    return additions


def covering_parent(domain: str, wildcards: dict[str, str]) -> str | None:
    for parent in sorted(wildcards, key=lambda value: (len(value), value)):
        if domain.endswith("." + parent):
            return wildcards[parent]
    return None


def wildcard_domain(pattern: str) -> str | None:
    # Keep IP addresses and context-specific/unsupported patterns exact.
    match = re.fullmatch(
        r"(?:https?://)?(?:\[\*\.\])?"
        r"(?P<host>[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*)(?::[0-9]+)?,\*",
        pattern,
    )
    if not match:
        return None
    host = match["host"].lower()
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return host
    return None


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(error.stderr.rstrip(), file=sys.stderr)
        sys.exit(1)
