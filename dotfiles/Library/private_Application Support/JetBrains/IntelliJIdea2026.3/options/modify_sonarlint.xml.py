from intellij_settings import Document, modify_and_write_settings
from intellij_settings.tool_paths import resolve_node


def modify(document: Document) -> None:
    document.set_component_option("SonarLintGlobalSettings", "nodejsPath", resolve_node())


if __name__ == "__main__":
    modify_and_write_settings(modify)
