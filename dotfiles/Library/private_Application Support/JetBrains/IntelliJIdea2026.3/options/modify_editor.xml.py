from intellij_settings import Document, modify_and_write_settings
from intellij_settings.matching import at_most_one
from lxml import etree


def modify(document: Document) -> None:
    document.set_component_option(
        "CodeInsightSettings", "ADD_UNAMBIGIOUS_IMPORTS_ON_THE_FLY", "true"
    )
    document.set_component_option("DaemonCodeAnalyzerSettings", "AUTOREPARSE_DELAY", "0")

    document.ensure_map_entry("EditorSettings", "languageBreadcrumbsMap", "JAVA", "true")
    document.set_component_option("EditorSettings", "IS_ENSURE_NEWLINE_AT_EOF", "true")
    document.set_component_option("EditorSettings", "REMOVE_TRAILING_BLANK_LINES", "true")
    document.set_component_option("EditorSettings", "LINE_NUMERATION", "HYBRID")
    document.set_component_option("EditorSettings", "IS_WHITESPACES_SHOWN", "true")
    document.set_component_option("EditorSettings", "IS_LEADING_WHITESPACES_SHOWN", "false")
    document.set_component_option("EditorSettings", "IS_INNER_WHITESPACES_SHOWN", "false")
    document.set_component_option("EditorSettings", "ADDITIONAL_PAGE_AT_BOTTOM", "true")
    document.set_component_option("JavaCodeFoldingSettings", "collapseAccessors", "true")

    # Inlay hints are enabled by default, and IntelliJ does not save default values.
    document.restore_default_component_option("InlayHintsSettings", "enabled")
    document.set_component_option("CodeVisionSettings", "enabled", "false")
    document.set_component_option("CodeVisionSettings", "defaultPosition", "Right")
    for group in (
        "change.signature",
        "component.usage",
        "inheritors",
        "problems",
        "python.web.structure",
        "references",
        "rename",
        "vcs.code.vision",
    ):
        document.ensure_map_entry(
            "CodeVisionSettings", "codeVisionGroupToPosition", group, "Default"
        )

    todo = ensure_todo_pattern(document, r"\btodo\b", r"\btodo\b.*")
    document.set_attribute(todo, "icon", "question")
    fixme = ensure_todo_pattern(document, r"\bfixme\b", r"\bfixme\b.*")
    document.set_attribute(fixme, "icon", "important")
    matt = ensure_todo_pattern(document, r"\bmatt\b", r"\bmatt\b.*")
    document.set_attribute(matt, "icon", "important")
    document.set_attribute(matt, "useCustomColors", "true")
    document.set_option(matt, "FOREGROUND", "fb4934")
    document.set_option(matt, "FONT_TYPE", "2")
    document.set_option(matt, "ERROR_STRIPE_COLOR", "fb4934")
    ensure_todo_pattern(document, r"\bxxx\b", r"\bxxx\b.*")


def ensure_todo_pattern(document: Document, prefix: str, pattern: str) -> etree._Element:
    component = document.ensure_component("TodoConfiguration")
    matches = [
        child
        for child in component
        if child.tag == "pattern" and (child.get("pattern") or "").startswith(prefix)
    ]
    match = at_most_one(matches, "TODO pattern", prefix)
    if match is not None:
        match.set("pattern", pattern)
        return match

    return document.append_element(component, "pattern", pattern=pattern)


if __name__ == "__main__":
    modify_and_write_settings(modify)
