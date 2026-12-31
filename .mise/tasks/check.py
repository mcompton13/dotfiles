#!/usr/bin/env python3
# fmt: off
#MISE description="Verify chezmoi apply against a temporary home"
# fmt: on
"""Verify chezmoi in a temporary home; run with ./mise run check."""

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def main() -> None:
    if "MISE_PROJECT_ROOT" not in os.environ:
        raise ValueError("Run this script through ./mise run check.")
    repo = Path(os.environ["MISE_PROJECT_ROOT"])
    with TemporaryDirectory(prefix="chezmoi-check-") as directory:
        check_temporary_home(repo, Path(directory))


def check_temporary_home(repo: Path, home: Path) -> None:
    preferences = seed_preferences(home)
    command = [
        "chezmoi",
        "--source",
        str(repo),
        "--destination",
        str(home),
        "apply",
    ]
    # The modify_ scripts need the interpreter from .chezmoi.toml.tmpl.
    run_in_home(command[:-1] + ["init"], home)
    run_in_home(command + ["--force", str(preferences)], home)
    first_apply = preferences.read_bytes()
    run_in_home(command + ["--force", str(preferences)], home)
    if preferences.read_bytes() != first_apply:
        raise ValueError("Brave Preferences changed on the second apply.")
    verify_preferences(json.loads(first_apply))
    run_in_home(command + ["--dry-run"], home)


def seed_preferences(home: Path) -> Path:
    preferences = home / (
        "Library/Application Support/BraveSoftware/Brave-Browser/Default/Preferences"
    )
    preferences.parent.mkdir(parents=True)
    fixture = {
        "unmanaged": "preserved",
        "brave": {"ai_chat": {"upstream_key": "preserved"}},
        "profile": {
            "content_settings": {
                "exceptions": {
                    "images": {
                        "[*.]legacy.invalid,*": {"setting": 1},
                    }
                }
            }
        },
    }
    preferences.write_text(json.dumps(fixture), encoding="utf-8")
    return preferences


def run_in_home(command: list[str], home: Path) -> None:
    subprocess.run(command, env={**os.environ, "HOME": str(home), **mise_directories()}, check=True)


def mise_directories() -> dict[str, str]:
    # Keep installed tools visible to the modify_ scripts under the temporary HOME.
    home = Path.home()
    return {
        "MISE_DATA_DIR": os.environ.get("MISE_DATA_DIR", str(home / ".local/share/mise")),
        "MISE_CACHE_DIR": os.environ.get("MISE_CACHE_DIR", str(home / "Library/Caches/mise")),
        "MISE_STATE_DIR": os.environ.get("MISE_STATE_DIR", str(home / ".local/state/mise")),
    }


def verify_preferences(preferences: object) -> None:
    search_guid = "485bf7d3-0215-45af-87dc-538868000501"
    expected = {
        "unmanaged": "preserved",
        "default_search_provider": {"guid": search_guid},
        "brave": {
            "default_private_search_provider_guid": search_guid,
            "ai_chat": {
                "upstream_key": "preserved",
                "autocomplete_provider_enabled": False,
                "context_menu_enabled": False,
                "show_toolbar_button": False,
            },
            "brave_vpn": {"show_button": False},
            "wallet": {"show_wallet_icon_on_toolbar": False},
            "enable_window_closing_confirm": True,
            "new_tab_page": {"show_branded_background_image": False},
            "rewards": {"show_brave_rewards_button_in_location_bar": False},
            "speedreader": {"enabled_for_all_sites": True},
        },
        "omnibox": {"prevent_url_elisions": True},
        "media_router": {"enable_media_router": False},
        "profile": {
            "default_content_setting_values": {
                "anti_abuse": 2,
                "cookies": 1,
                "images": 2,
            },
            "content_settings": {
                "exceptions": {
                    "images": {
                        "[*.]legacy.invalid,*": {"setting": 1},
                        "[*.]amazon.com,*": {"setting": 1},
                        "[*.]wolframalpha.com,*": {"setting": 1},
                    }
                }
            },
        },
    }
    verify_expected(preferences, expected)


def verify_expected(actual: object, expected: object, path: str = "Preferences") -> None:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            raise TypeError(f"{path}: expected an object, got {actual!r}.")
        for key, value in expected.items():
            if key not in actual:
                raise ValueError(f"{path}.{key}: missing expected preference.")
            verify_expected(actual[key], value, f"{path}.{key}")
    elif type(actual) is not type(expected) or actual != expected:
        raise ValueError(f"{path}: expected {expected!r}, got {actual!r}.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
