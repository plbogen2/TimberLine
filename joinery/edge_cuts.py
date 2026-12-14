"""Edge-based joinery techniques: Rabbet, Dado / Groove, and Half-Lap."""

import adsk.core
import adsk.fusion

import joinery_tools
from joinery import base


def execute_edge_joint(
    joint_type: str,
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    edge: adsk.fusion.BRepEdge,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Cut a Rabbet, Dado / Groove, or Half-Lap parallel to ``edge`` on ``face``."""
    sketch = comp.sketches.add(face)
    bounds = base.face_bounds_2d(sketch, face)
    p0 = sketch.modelToSketchSpace(edge.startVertex.geometry)
    p1 = sketch.modelToSketchSpace(edge.endVertex.geometry)
    sketch.deleteMe()

    ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
    use_offset = joint_type in ("Dado / Groove", "Stopped Dado (Blind)") or (
        joint_type == "Half-Lap" and ref_sel and ref_sel.selectionCount > 0
    )
    offset = base.get_val(inputs, "jointOffset") if use_offset else 0.0
    clr = max(0.0, base.get_opt_val(inputs, "jointClearance"))
    width = base.get_val(inputs, "jointWidth")
    depth = base.get_val(inputs, "jointDepth")
    stop_inset = (
        max(0.0, base.get_opt_val(inputs, "holeInset"))
        if joint_type == "Stopped Dado (Blind)"
        else 0.0
    )
    if joint_type in ("Dado / Groove", "Stopped Dado (Blind)") and clr > 0.0:
        offset = max(0.0, offset - clr)
        width += 2.0 * clr
    elif joint_type == "Rabbet" and clr > 0.0:
        width += clr
    rect = joinery_tools.compute_edge_strip_rect(
        bounds,
        (p0.x, p0.y),
        (p1.x, p1.y),
        width,
        offset=offset,
        stop_inset=stop_inset,
    )
    base.cut_rect_on_face(comp, face, rect, depth + clr, joint_type)
