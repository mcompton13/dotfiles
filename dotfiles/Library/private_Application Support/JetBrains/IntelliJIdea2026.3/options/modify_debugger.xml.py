from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    document.set_component_option(
        "DebuggerSettings", "RUN_HOTSWAP_AFTER_COMPILE", "RunHotswapAlways"
    )
    views = document.ensure_child(document.ensure_component("XDebuggerSettings"), "data-views")
    document.set_option(views, "showLibraryStackFrames", "true")


if __name__ == "__main__":
    modify_and_write_settings(modify)
