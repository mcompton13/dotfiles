from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    document.set_component_option(
        "GitToolBoxAppSettings2", "commitMessageIssueKeyValidation", "true"
    )
    document.set_component_option("GitToolBoxAppSettings2", "showPromos", "false")
    document.set_component_option("GitToolBoxAppSettings2", "useClickLinkActionToOpenLinks", "true")

    completions = document.ensure_child(
        document.ensure_component_option("GitToolBoxAppSettings2", "completionConfigs"), "list"
    )
    pattern = document.ensure_list_item(completions, "CommitCompletionConfig", "type", "PATTERN")
    document.set_option(pattern, "pattern", r"[a-z]+/[^\d]*(\d+).*")
    document.ensure_list_item(completions, "CommitCompletionConfig", "type", "ISSUE_NAVIGATION")

    decorations = document.ensure_child(
        document.ensure_component_option("GitToolBoxAppSettings2", "decorationParts"), "list"
    )
    document.delete(decorations, "DecorationPartConfig")
    for decoration_type in ("BRANCH", "STATUS", "CHANGED_COUNT"):
        decoration = document.append_element(decorations, "DecorationPartConfig")
        document.set_option(decoration, "type", decoration_type)


if __name__ == "__main__":
    modify_and_write_settings(modify)
