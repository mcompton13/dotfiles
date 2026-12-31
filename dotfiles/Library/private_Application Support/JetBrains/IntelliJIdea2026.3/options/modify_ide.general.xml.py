from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    document.set_component_option("GeneralSettings", "confirmExit", "false")
    document.set_component_option("GeneralSettings", "confirmOpenNewProject2", "0")
    for widget, visible in (
        ("Memory", "true"),
        ("IdeaVimMode", "false"),
        ("LanguageServiceStatusBarWidget", "false"),
        ("github.copilot.statusBarWidgetFactory", "false"),
    ):
        document.ensure_map_entry("StatusBar", "widgets", widget, visible)
    document.ensure_component_entry("Registry", "ide.experimental.ui", "true")


if __name__ == "__main__":
    modify_and_write_settings(modify)
