from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    # Unlike most IntelliJ maps, these entries sit directly in the option, with no <map> node.
    places = document.ensure_component_option("TextDiffSettings", "PLACES_MAP")
    default = document.ensure_named_child(places, "entry", "key", "Default")
    settings = document.ensure_child(default, "PlaceSettings")
    document.set_option(settings, "SHOW_WHITESPACES", "true")


if __name__ == "__main__":
    modify_and_write_settings(modify)
