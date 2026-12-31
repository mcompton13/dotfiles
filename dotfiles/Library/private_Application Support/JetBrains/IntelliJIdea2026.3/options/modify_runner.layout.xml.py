from intellij_settings import Document, modify_and_write_settings


def modify(document: Document) -> None:
    layout = document.ensure_component("RunnerLayoutSettings")

    java_runner = document.ensure_named_child(layout, "runner", "id", "JavaRunner")
    java_console = document.ensure_list_item(java_runner, "ViewImpl", "ID", "ConsoleContent")
    document.set_option(java_console, "placeInGrid", "bottom")
    java_tabs = document.ensure_list_item(java_runner, "TabImpl", "bottomProportion")
    document.set_option(java_tabs, "bottomProportion", "0.0")

    debug_runner = document.ensure_named_child(layout, "runner", "id", "Debug")
    frame = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "FrameContent")
    document.set_option(frame, "placeInGrid", "left")
    variables = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "VariablesContent")
    document.set_option(variables, "placeInGrid", "center")
    console = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "ConsoleContent")
    document.set_option(console, "placeInGrid", "bottom")
    document.set_option(console, "tabIndex", "1")
    threads = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "ThreadsContent")
    document.set_option(threads, "minimizedInGrid", "true")
    document.set_option(threads, "placeInGrid", "left")
    memory = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "MemoryView")
    document.set_option(memory, "minimizedInGrid", "true")
    document.set_option(memory, "placeInGrid", "right")
    overhead = document.ensure_list_item(debug_runner, "ViewImpl", "ID", "OverheadMonitor")
    document.set_option(overhead, "minimizedInGrid", "true")
    document.set_option(overhead, "placeInGrid", "right")

    tabs = document.ensure_list_item(debug_runner, "TabImpl", "defaultIndex")
    document.set_option(tabs, "bottomProportion", "0.0")
    document.set_option(tabs, "defaultIndex", "1")
    document.set_option(tabs, "index", "1")


if __name__ == "__main__":
    modify_and_write_settings(modify)
