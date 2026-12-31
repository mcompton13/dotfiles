from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    # Both are enabled by default, and IntelliJ does not save default values.
    document.restore_default_component_option("GitToolBoxBlameAppConfig", "showBlameWidget")
    document.restore_default_component_option("GitToolBoxBlameAppConfig", "showEditorInlineBlame")


if __name__ == "__main__":
    modify_and_write_settings(modify)
