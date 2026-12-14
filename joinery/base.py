"""Shared Fusion geometry and parameter helpers for joinery technique modules."""

import adsk.core
import adsk.fusion

import joinery_tools


def face_bounds_2d(
    sketch: adsk.fusion.Sketch, face: adsk.fusion.BRepFace
) -> joinery_tools.Rect2D:
    us = []
    vs = []
    for i in range(face.vertices.count):
        pt = sketch.modelToSketchSpace(face.vertices.item(i).geometry)
        us.append(pt.x)
        vs.append(pt.y)
    return (min(us), min(vs), max(us), max(vs))


def measure_body_depth_into_face(
    sketch: adsk.fusion.Sketch, body, fallback_span: bool = False
) -> float:
    """Measure how deep ``body`` extends behind ``sketch``'s plane (``-Z``)."""
    bb = body.boundingBox
    zs = []
    for x in (bb.minPoint.x, bb.maxPoint.x):
        for y in (bb.minPoint.y, bb.maxPoint.y):
            for z in (bb.minPoint.z, bb.maxPoint.z):
                zs.append(
                    sketch.modelToSketchSpace(adsk.core.Point3D.create(x, y, z)).z
                )
    depth = -min(zs)
    if depth > 1e-4:
        return depth
    return max(0.0, max(zs) - min(zs)) if fallback_span else 0.0


def target_component_for_face(
    design: adsk.fusion.Design, face: adsk.fusion.BRepFace
) -> adsk.fusion.Component:
    body = face.body
    if body and body.parentComponent:
        return body.parentComponent
    return design.activeComponent


def poly_bbox(poly: list) -> joinery_tools.Rect2D:
    """Return ``(u_min, v_min, u_max, v_max)`` bounding box of 2D polygon points."""
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs), min(ys), max(xs), max(ys))


def collect_profiles_in_rects(
    sketch: adsk.fusion.Sketch,
    rects: list,
    tol: float = 1e-3,
) -> adsk.core.ObjectCollection:
    """Return sketch profiles whose bounding boxes lie inside any rect in ``rects``.

    Prevents extruding the projected outer face boundary when sketching on a BRepFace.
    """
    profs = adsk.core.ObjectCollection.create()
    for i in range(sketch.profiles.count):
        prof = sketch.profiles.item(i)
        bb = getattr(prof, "boundingBox", None)
        if bb is None:
            profs.add(prof)
            continue
        for u0, v0, u1, v1 in rects:
            ru0, ru1 = (u0, u1) if u0 <= u1 else (u1, u0)
            rv0, rv1 = (v0, v1) if v0 <= v1 else (v1, v0)
            if (
                bb.minPoint.x >= ru0 - tol
                and bb.maxPoint.x <= ru1 + tol
                and bb.minPoint.y >= rv0 - tol
                and bb.maxPoint.y <= rv1 + tol
            ):
                profs.add(prof)
                break
    return profs


def cut_profiles(
    comp: adsk.fusion.Component,
    profiles,
    depth_cm: float,
) -> None:
    extrudes = comp.features.extrudeFeatures
    ext_input = extrudes.createInput(
        profiles, adsk.fusion.FeatureOperations.CutFeatureOperation
    )
    ext_input.setDistanceExtent(False, adsk.core.ValueInput.createByReal(-depth_cm))
    extrudes.add(ext_input)


def cut_rects_on_face(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    rects: list,
    depth_cm: float,
    name: str,
) -> None:
    if not rects:
        return
    sketch = comp.sketches.add(face)
    sketch.name = name
    lines = sketch.sketchCurves.sketchLines
    for u0, v0, u1, v1 in rects:
        lines.addTwoPointRectangle(
            adsk.core.Point3D.create(u0, v0, 0.0),
            adsk.core.Point3D.create(u1, v1, 0.0),
        )
    profs = collect_profiles_in_rects(sketch, rects)
    if profs.count > 0:
        cut_profiles(comp, profs, depth_cm)


def cut_rect_on_face(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    rect: joinery_tools.Rect2D,
    depth_cm: float,
    name: str,
) -> None:
    cut_rects_on_face(comp, face, [rect], depth_cm, name)


def cut_circles_on_plane(
    comp: adsk.fusion.Component,
    plane,
    centers_3d: list,
    dia_cm: float,
    depth_cm: float,
    name: str,
) -> None:
    sketch = comp.sketches.add(plane)
    sketch.name = name
    radius = dia_cm / 2.0
    circles = sketch.sketchCurves.sketchCircles
    circle_rects = []
    for c3 in centers_3d:
        cp = sketch.modelToSketchSpace(c3)
        circles.addByCenterRadius(adsk.core.Point3D.create(cp.x, cp.y, 0.0), radius)
        circle_rects.append((cp.x - radius, cp.y - radius, cp.x + radius, cp.y + radius))

    profs = collect_profiles_in_rects(sketch, circle_rects)
    if profs.count > 0:
        cut_profiles(comp, profs, depth_cm)


def get_val(inputs: adsk.core.CommandInputs, input_id: str) -> float:
    return adsk.core.ValueCommandInput.cast(inputs.itemById(input_id)).value


def get_opt_val(
    inputs: adsk.core.CommandInputs, input_id: str, default: float = 0.0
) -> float:
    ctrl = adsk.core.ValueCommandInput.cast(inputs.itemById(input_id))
    return ctrl.value if ctrl is not None else default


def get_int(inputs: adsk.core.CommandInputs, input_id: str) -> int:
    return adsk.core.IntegerSpinnerCommandInput.cast(
        inputs.itemById(input_id)
    ).value
