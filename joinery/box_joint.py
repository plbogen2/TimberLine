"""Box / Finger joint joinery technique."""

import adsk.core
import adsk.fusion

import joinery_tools
from joinery import base


def execute_box_joint(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    inputs: adsk.core.CommandInputs,
    cut_even: bool = True,
) -> None:
    """Cut alternating rectangular finger slots across ``face``."""
    sketch = comp.sketches.add(face)
    bounds = base.face_bounds_2d(sketch, face)
    sketch.deleteMe()

    w_ctrl = adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth"))
    finger_w = w_ctrl.value if w_ctrl and w_ctrl.value > 0 else 0.0
    clr = max(0.0, base.get_opt_val(inputs, "jointClearance"))
    depth = base.get_val(inputs, "jointDepth") + clr
    if finger_w > 0.0:
        rects = joinery_tools.compute_finger_cut_rects(
            bounds, cut_even=cut_even, finger_width=finger_w
        )
    else:
        count = base.get_int(inputs, "holeCount")
        rects = joinery_tools.compute_finger_cut_rects(bounds, count, cut_even=cut_even)
    if clr > 0.0:
        u_span = bounds[2] - bounds[0]
        v_span = bounds[3] - bounds[1]
        if u_span >= v_span:
            rects = [(r[0] - clr, r[1], r[2] + clr, r[3]) for r in rects]
        else:
            rects = [(r[0], r[1] - clr, r[2], r[3] + clr) for r in rects]
    base.cut_rects_on_face(comp, face, rects, depth, "Box Joint")
