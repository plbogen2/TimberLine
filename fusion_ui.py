"""Shared Autodesk Fusion UI registration helpers."""

import os
import traceback
from typing import Callable, List

import adsk.core


def log_exception(context: str) -> None:
    """Log non-fatal handler exceptions to Fusion's text console instead of swallowing."""
    app = adsk.core.Application.get()
    if app and hasattr(app, "log"):
        app.log(f"[TimberLine] {context}:\n{traceback.format_exc()}")


def add_dropdown(
    inputs,
    input_id: str,
    label: str,
    items,
    default_index: int = 0,
    visible: bool = True,
):
    """Create a TextListDropDownCommandInput populated with ``items``."""
    dd = inputs.addDropDownCommandInput(
        input_id, label, adsk.core.DropDownStyles.TextListDropDownStyle
    )
    for idx, item in enumerate(items):
        dd.listItems.add(item, idx == default_index, "")
    dd.isVisible = visible
    return dd


def add_selection(
    inputs,
    input_id: str,
    label: str,
    prompt: str,
    filters,
    min_sel: int = 0,
    max_sel: int = 1,
    visible: bool = True,
):
    """Create a SelectionCommandInput with selection filters and limits."""
    sel = inputs.addSelectionInput(input_id, label, prompt)
    for flt in filters:
        sel.addSelectionFilter(flt)
    sel.setSelectionLimits(min_sel, max_sel)
    sel.isVisible = visible
    return sel


def wire_handlers(cmd, handlers: List, **event_handlers) -> None:
    """Attach command event handlers (execute, executePreview, inputChanged, validateInputs)."""
    for event_name, handler in event_handlers.items():
        if handler is not None:
            getattr(cmd, event_name).add(handler)
            handlers.append(handler)


def _remove_legacy_control(
    ui: adsk.core.UserInterface, panel_id: str, cmd_id: str
) -> None:
    if panel_id == "SolidCreatePanel":
        return
    legacy_panel = ui.allToolbarPanels.itemById("SolidCreatePanel")
    if legacy_panel:
        legacy_ctrl = legacy_panel.controls.itemById(cmd_id)
        if legacy_ctrl:
            legacy_ctrl.deleteMe()


def register_panel_command(
    ui: adsk.core.UserInterface,
    panel_id: str,
    cmd_id: str,
    cmd_name: str,
    cmd_desc: str,
    resource_dir: str,
    created_handler_factory: Callable[[], adsk.core.CommandCreatedEventHandler],
    handlers: List,
) -> None:
    """Register a command definition and add a promoted button to a toolbar panel."""
    resource_arg = resource_dir if os.path.isdir(resource_dir) else ""
    cmd_def = ui.commandDefinitions.itemById(cmd_id)
    if not cmd_def:
        cmd_def = ui.commandDefinitions.addButtonDefinition(
            cmd_id, cmd_name, cmd_desc, resource_arg
        )

    on_created = created_handler_factory()
    cmd_def.commandCreated.add(on_created)
    handlers.append(on_created)

    _remove_legacy_control(ui, panel_id, cmd_id)

    panel = ui.allToolbarPanels.itemById(panel_id)
    if not panel:
        solid_tab = ui.allToolbarTabs.itemById("SolidTab")
        if solid_tab:
            panel = solid_tab.toolbarPanels.add(
                panel_id, "TimberLine", "SolidCreatePanel", False
            )
    if panel and not panel.controls.itemById(cmd_id):
        cntrl = panel.controls.addCommand(cmd_def)
        cntrl.isPromotedByDefault = True
        cntrl.isPromoted = True


def unregister_panel_command(
    ui: adsk.core.UserInterface,
    panel_id: str,
    cmd_id: str,
) -> None:
    """Remove a command button from a toolbar panel and delete its definition."""
    _remove_legacy_control(ui, panel_id, cmd_id)

    panel = ui.allToolbarPanels.itemById(panel_id)
    if panel:
        cntrl = panel.controls.itemById(cmd_id)
        if cntrl:
            cntrl.deleteMe()
        if panel.controls.count == 0:
            panel.deleteMe()

    cmd_def = ui.commandDefinitions.itemById(cmd_id)
    if cmd_def:
        cmd_def.deleteMe()
