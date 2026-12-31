import base64

from intellij_settings import Document, modify_and_write_settings
from intellij_settings.matching import at_most_one
from lxml import etree

VIM_OWNED_SHORTCUTS = (
    "ctrl pressed B",
    "ctrl pressed C",
    "ctrl pressed E",
    "ctrl pressed F",
    "ctrl pressed H",
    "ctrl pressed K",
    "ctrl pressed L",
    "ctrl pressed N",
    "ctrl pressed R",
    "ctrl pressed W",
    "ctrl pressed LEFT",
    "ctrl pressed RIGHT",
    "pressed TAB",
    "shift pressed DOWN",
    "shift pressed ENTER",
    "shift pressed LEFT",
    "shift pressed RIGHT",
    "shift pressed UP",
)


def modify(document: Document) -> None:
    state = document.ensure_child(document.ensure_component("VimSettings"), "state")
    document.set_attribute(state, "enabled", "true")
    if state.get("version") is None:
        # NOTE: Really only care about the `enabled` attribute getting set to true, but add this if
        # generating a completly missing vim_settings.xml
        document.set_attribute(state, "version", "7")

    editor = document.ensure_child(document.ensure_component("VimEditorSettings"), "editor")
    key_repeat = document.ensure_child(editor, "key-repeat")
    document.set_attribute(key_repeat, "enabled", "false")

    conflicts = document.ensure_child(
        document.ensure_component("VimKeySettings"), "shortcut-conflicts"
    )
    for shortcut in VIM_OWNED_SHORTCUTS:
        conflict = ensure_shortcut_conflict(document, conflicts, shortcut)
        document.set_attribute(conflict, "owner", "vim")


def ensure_shortcut_conflict(
    document: Document, conflicts: etree._Element, shortcut: str
) -> etree._Element:
    encoded = base64.b64encode(shortcut.encode()).decode()
    matches = [
        conflict
        for conflict in conflicts.findall("shortcut-conflict")
        if conflict.findtext("text") == encoded
    ]
    match = at_most_one(matches, "shortcut conflict", shortcut)
    if match is not None:
        return match

    conflict = document.append_element(conflicts, "shortcut-conflict")
    text = document.append_element(conflict, "text", encoding="base64")
    text.text = encoded
    return conflict


if __name__ == "__main__":
    modify_and_write_settings(modify)
