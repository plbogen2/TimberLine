"""Sliding dovetail (negative slot or positive male tail) joinery technique."""

import math

import adsk.core
import adsk.fusion

from joinery import base


def _read_dropdown(inputs: adsk.core.CommandInputs, input_id: str, default: str) -> str:
    ctrl = adsk.core.DropDownCommandInput.cast(inputs.itemById(input_id))
    if ctrl and ctrl.selectedItem:
        return ctrl.selectedItem.name
    return default


def execute_sliding_dovetail(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Cut a dovetail slot (negative) or add a male dovetail (positive) on ``face``."""
    offset = base.get_val(inputs, "jointOffset")
    neck_w = base.get_val(inputs, "jointWidth")
    depth = base.get_val(inputs, "jointDepth")
    direction = _read_dropdown(inputs, "dovetailDir", "Along Face (Long)")
    polarity = _read_dropdown(inputs, "dovetailPolarity", "Slot (Negative / Cut)")

    ang_ctrl = adsk.core.ValueCommandInput.cast(inputs.itemById("dovetailAngle"))
    if ang_ctrl and ang_ctrl.value > 0:
        flare = depth * math.tan(ang_ctrl.value)
    else:
        flare = depth / 7.0

    ref_sk = comp.sketches.add(face)
    u_min, v_min, u_max, v_max = base.face_bounds_2d(ref_sk, face)
    u_span = u_max - u_min
    v_span = v_max - v_min
    mid_u = 0.5 * (u_min + u_max)
    mid_v = 0.5 * (v_min + v_max)

    # Along Face runs parallel to the longer axis; cross-section varies on the shorter axis.
    run_along_v = (v_span >= u_span) if direction.startswith("Along") else (v_span < u_span)
    if run_along_v:
        c = mid_u + offset
        span = v_span
        lp0 = adsk.core.Point3D.create(u_min, mid_v, 0.0)
        lp1 = adsk.core.Point3D.create(u_max, mid_v, 0.0)
        axis_is_u = True
    else:
        c = mid_v + offset
        span = u_span
        lp0 = adsk.core.Point3D.create(mid_u, v_min, 0.0)
        lp1 = adsk.core.Point3D.create(mid_u, v_max, 0.0)
        axis_is_u = False

    axis_line = ref_sk.sketchCurves.sketchLines.addByTwoPoints(lp0, lp1)
    axis_line.isConstruction = True

    p_in = comp.constructionPlanes.createInput()
    p_in.setByAngle(axis_line, adsk.core.ValueInput.createByString("90 deg"), face)
    cut_plane = comp.constructionPlanes.add(p_in)

    d_sk = comp.sketches.add(cut_plane)
    is_positive = polarity.startswith("Dovetail (Positive")
    d_sk.name = "Sliding Dovetail (Positive)" if is_positive else "Sliding Dovetail Slot"
    half_n = 0.5 * neck_w
    half_b = half_n + flare

    if is_positive:
        trap = [
            (c - half_n, -0.01),
            (c + half_n, -0.01),
            (c + half_b, depth),
            (c - half_b, depth),
        ]
        op = adsk.fusion.FeatureOperations.JoinFeatureOperation
        half_ext = span / 2.0
    else:
        trap = [
            (c - half_n, 0.01),
            (c + half_n, 0.01),
            (c + half_b, -depth),
            (c - half_b, -depth),
        ]
        op = adsk.fusion.FeatureOperations.CutFeatureOperation
        half_ext = span / 2.0 + 0.05

    pts = []
    for coord, z_val in trap:
        p3_f = (
            adsk.core.Point3D.create(coord, mid_v, z_val)
            if axis_is_u
            else adsk.core.Point3D.create(mid_u, coord, z_val)
        )
        p2 = d_sk.modelToSketchSpace(ref_sk.sketchToModelSpace(p3_f))
        pts.append(adsk.core.Point3D.create(p2.x, p2.y, 0.0))

    lines = d_sk.sketchCurves.sketchLines
    for i in range(4):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 4])

    if d_sk.profiles.count > 0:
        ext_in = comp.features.extrudeFeatures.createInput(d_sk.profiles.item(0), op)
        ext_in.setDistanceExtent(True, adsk.core.ValueInput.createByReal(half_ext))
        comp.features.extrudeFeatures.add(ext_in)
