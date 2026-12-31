from intellij_settings import Document, modify_and_write_settings
from intellij_settings.tool_paths import resolve_fish


def modify(document: Document) -> None:
    document.set_component_option("TerminalOptionsProvider", "myShellPath", resolve_fish())
    document.set_component_option("TerminalOptionsProvider", "mySoundBell", "false")
    document.set_component_option("TerminalOptionsProvider", "enforceMinContrastRatio", "false")


if __name__ == "__main__":
    modify_and_write_settings(modify)
