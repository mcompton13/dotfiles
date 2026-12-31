from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    # "suppressed" is the grammar checker's exception list: Settings > Editor > Natural Languages,
    # "Exceptions" tab. The "Add exception" quick-fix on a highlighted mistake appends to it.
    context = document.ensure_child(
        document.ensure_component_option("GraziConfig", "suppressingContext"), "SuppressingContext"
    )
    suppressed = document.ensure_child(
        document.ensure_named_child(context, "option", "name", "suppressed"), "set"
    )
    document.ensure_named_child(suppressed, "option", "value", "MacOS")


if __name__ == "__main__":
    modify_and_write_settings(modify)
