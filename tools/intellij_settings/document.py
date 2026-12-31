"""The `Document` wrapper that modify scripts use to change an IntelliJ settings XML tree."""

from typing import BinaryIO

from lxml import etree

from intellij_settings.matching import at_most_one


class Document:
    """Idempotent operations for modifying an IntelliJ settings XML tree."""

    def __init__(self, tree: etree._ElementTree) -> None:
        self.tree = tree
        self.root = tree.getroot()

    def ensure_component(self, name: str) -> etree._Element:
        return self.ensure_named_child(self.root, "component", "name", name)

    def set_component_option(self, component_name: str, name: str, value: str) -> etree._Element:
        option = self.ensure_component_option(component_name, name)
        option.set("value", value)
        return option

    def ensure_component_option(self, component_name: str, name: str) -> etree._Element:
        return self.ensure_named_child(
            self.ensure_component(component_name),
            "option",
            "name",
            name,
        )

    def restore_default_component_option(self, component_name: str, name: str) -> None:
        """Remove any saved value, so that IntelliJ applies its built-in default."""
        component = at_most_one(
            self.matching_children(self.root, "component", name=component_name),
            "component",
            component_name,
        )
        if component is None:
            return

        option = at_most_one(self.matching_children(component, "option", name=name), "option", name)
        if option is not None:
            component.remove(option)
            if len(component) == 0 and not (component.text or "").strip():
                component.text = None

    def set_option(self, parent: etree._Element, name: str, value: str) -> etree._Element:
        option = self.ensure_named_child(parent, "option", "name", name)
        option.set("value", value)
        return option

    def ensure_map_entry(
        self,
        component_name: str,
        option_name: str,
        key: str,
        value: str,
    ) -> etree._Element:
        option = self.ensure_component_option(component_name, option_name)
        mapping = self.ensure_child(option, "map")
        entry = self.ensure_named_child(mapping, "entry", "key", key)
        entry.set("value", value)
        return entry

    def ensure_component_entry(self, component_name: str, key: str, value: str) -> etree._Element:
        entry = self.ensure_named_child(self.ensure_component(component_name), "entry", "key", key)
        entry.set("value", value)
        return entry

    def ensure_list_item(
        self,
        parent: etree._Element,
        tag: str,
        identity_name: str,
        identity_value: str | None = None,
    ) -> etree._Element:
        matches = [
            item
            for item in parent
            if item.tag == tag
            and any(
                option.tag == "option"
                and option.get("name") == identity_name
                and (identity_value is None or option.get("value") == identity_value)
                for option in item
            )
        ]
        match = at_most_one(matches, tag, f"{identity_name}={identity_value!r}")
        if match is not None:
            return match

        item = self.append_element(parent, tag)
        if identity_value is not None:
            self.set_option(item, identity_name, identity_value)
        return item

    def ensure_child(self, parent: etree._Element, tag: str) -> etree._Element:
        match = at_most_one([child for child in parent if child.tag == tag], tag, "child tag")
        if match is not None:
            return match
        return self.append_element(parent, tag)

    def append_element(self, parent: etree._Element, tag: str, **attributes: str) -> etree._Element:
        return etree.SubElement(parent, tag, **attributes)

    @staticmethod
    def set_attribute(element: etree._Element, name: str, value: str) -> None:
        element.set(name, value)

    @staticmethod
    def delete(
        parent: etree._Element,
        tag: str,
        **attributes: str,
    ) -> None:
        matches = [
            child
            for child in parent
            if child.tag == tag
            and all(child.get(key) == value for key, value in attributes.items())
        ]
        for child in matches:
            parent.remove(child)

    def write(self, stream: BinaryIO) -> None:
        etree.indent(self.tree, space="  ")
        stream.write(etree.tostring(self.tree, encoding="UTF-8", xml_declaration=True))

    def ensure_named_child(
        self,
        parent: etree._Element,
        tag: str,
        attribute: str,
        value: str,
    ) -> etree._Element:
        match = at_most_one(
            self.matching_children(parent, tag, **{attribute: value}), tag, f"{attribute}={value!r}"
        )
        if match is not None:
            return match
        return self.append_element(parent, tag, **{attribute: value})

    @staticmethod
    def matching_children(
        parent: etree._Element,
        tag: str,
        **attributes: str,
    ) -> list[etree._Element]:
        return [
            child
            for child in parent
            if child.tag == tag
            and all(child.get(key) == value for key, value in attributes.items())
        ]
