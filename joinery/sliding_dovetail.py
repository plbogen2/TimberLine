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


def _add_polygon(lines, d_sk, ref_sk, pts_cz, axis_is_u: bool, mid_u: float, mid_v: float) -> None:
    pts = []
    for coord, z_val in pts_cz:
        p3_f = (
            adsk.core.Point3D.create(coord, mid_v, z_val)
            if axis_is_u
            else adsk.core.Point3D.create(mid_u, coord, z_val)
        )
        p2 = d_sk.modelToSketchSpace(ref_sk.sketchToModelSpace(p3_f))
        pts.append(adsk.core.Point3D.create(p2.x, p2.y, 0.0))
    for i in range(len(pts)):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % len(pts)])


def execute_sliding_dovetail(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Cut a dovetail slot (negative) or cut shoulders for a male dovetail (positive) on ``face``."""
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
        s_min, s_max = u_min, u_max
        c = mid_u + offset
        span = v_span
        lp0 = adsk.core.Point3D.create(u_min, mid_v, 0.0)
        lp1 = adsk.core.Point3D.create(u_max, mid_v, 0.0)
        axis_is_u = True
    else:
        s_min, s_max = v_min, v_max
        c = mid_v + offset
        span = u_span
        lp0 = adsk.core.Point3D.create(mid_u, v_min, 0.0)
        lp1 = adsk.core.Point3D.create(mid_u, v_max, 0.0)
        axis_is_u = False

    axis_line = ref_sk.sketchCurves.sketchLines.addByTwoPoints(lp0, lp1)
    axis_line.isConstruction = True
    ref_sk.isVisible = False

    p_in = comp.constructionPlanes.createInput()
    p_in.setByAngle(axis_line, adsk.core.ValueInput.createByString("90 deg"), face)
    cut_plane = comp.constructionPlanes.add(p_in)

    d_sk = comp.sketches.add(cut_plane)
    is_positive = polarity.startswith("Dovetail (Positive")
    d_sk.name = "Sliding Dovetail (Male)" if is_positive else "Sliding Dovetail Slot"
    half_n = 0.5 * neck_w
    half_b = half_n + flare
    lines = d_sk.sketchCurves.sketchLines

    if is_positive:
        # Carve left and right shoulders down to -depth, leaving a male dovetail
        # (neck_w at root z=-depth, wider neck_w+2*flare at face z=0).
        if c - half_b > s_min + 1e-4:
            _add_polygon(
                lines,
                d_sk,
                ref_sk,
                [
                    (s_min - 0.05, 0.01),
                    (c - half_b, 0.01),
                    (c - half_n, -depth),
                    (s_min - 0.05, -depth),
                ],
                axis_is_u,
                mid_u,
                mid_v,
            )
        if s_max - (c + half_b) > 1e-4:
            _add_polygon(
                lines,
                d_sk,
                ref_sk,
                [
                    (c + half_b, 0.01),
                    (s_max + 0.05, 0.01),
                    (s_max + 0.05, -depth),
                    (c + half_n, -depth),
                ],
                axis_is_u,
                mid_u,
                mid_v,
            )
    else:
        _add_polygon(
            lines,
            d_sk,
            ref_sk,
            [
                (c - half_n, 0.01),
                (c + half_n, 0.01),
                (c + half_b, -depth),
                (c - half_b, -depth),
            ],
            axis_is_u,
            mid_u,
            mid_v,
        )

    if d_sk.profiles.count > 0:
        profs = adsk.core.ObjectCollection.create()
        for i in range(d_sk.profiles.count):
            profs.add(d_sk.profiles.item(i))
        ext_in = comp.features.extrudeFeatures.createInput(
            profs, adsk.fusion.FeatureOperations.CutFeatureOperation
        )
        ext_in.setDistanceExtent(
            True, adsk.core.ValueInput.createByReal(span / 2.0 + 0.05)
        )
        if getattr(face, "body", None) is not None:
            ext_in.participantBodies = [face.body]
        comp.features.extrudeFeatures.add(ext_in)
