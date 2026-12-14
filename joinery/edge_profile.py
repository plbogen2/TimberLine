"""Furniture shaping & edge profiles: Leg Taper, Edge Chamfer, and Edge Roundover."""

import adsk.core
import adsk.fusion

from joinery import base


def execute_leg_taper(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    edge: adsk.fusion.BRepEdge,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Cut a tapered wedge along ``edge`` starting ``jointOffset`` from the opposite end."""
    taper_amt = base.get_val(inputs, "jointWidth")
    start_from_top = base.get_val(inputs, "jointOffset")
    cut_depth = base.get_val(inputs, "jointDepth")

    sketch = comp.sketches.add(face)
    sketch.name = "Leg Taper"
    u_min, v_min, u_max, v_max = base.face_bounds_2d(sketch, face)
    p0 = sketch.modelToSketchSpace(edge.startVertex.geometry)
    p1 = sketch.modelToSketchSpace(edge.endVertex.geometry)
    du = abs(p0.x - p1.x)
    dv = abs(p0.y - p1.y)

    if du >= dv:
        # Edge runs along U (foot/side); taper along V from u_min+start_from_top -> u_max
        v_edge = 0.5 * (p0.y + p1.y)
        is_bottom = abs(v_edge - v_min) <= abs(v_edge - v_max)
        e_v = v_min - 0.01 if is_bottom else v_max + 0.01
        in_v = v_min + taper_amt if is_bottom else v_max - taper_amt
        u_start = min(u_max - 0.05, u_min + start_from_top)
        tri = [(u_start, e_v), (u_max + 0.01, e_v), (u_max + 0.01, in_v)]
    else:
        u_edge = 0.5 * (p0.x + p1.x)
        is_left = abs(u_edge - u_min) <= abs(u_edge - u_max)
        e_u = u_min - 0.01 if is_left else u_max + 0.01
        in_u = u_min + taper_amt if is_left else u_max - taper_amt
        v_start = min(v_max - 0.05, v_min + start_from_top)
        tri = [(e_u, v_start), (e_u, v_max + 0.01), (in_u, v_max + 0.01)]

    lines = sketch.sketchCurves.sketchLines
    pts = [adsk.core.Point3D.create(x, y, 0.0) for x, y in tri]
    for i in range(3):
        lines.addByTwoPoints(pts[i], pts[(i + 1) % 3])

    profs = base.collect_profiles_in_rects(sketch, [base.poly_bbox(tri)])
    if profs.count > 0:
        base.cut_profiles(comp, profs, cut_depth)


def execute_edge_chamfer(
    comp: adsk.fusion.Component,
    _face: adsk.fusion.BRepFace,
    edge: adsk.fusion.BRepEdge,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Apply an equal-distance chamfer to ``edge``."""
    dist = base.get_val(inputs, "jointWidth")
    edges = adsk.core.ObjectCollection.create()
    edges.add(edge)
    chamfers = comp.features.chamferFeatures
    ch_in = chamfers.createInput2()
    ch_in.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
        edges, adsk.core.ValueInput.createByReal(dist), False
    )
    chamfers.add(ch_in)


def execute_edge_roundover(
    comp: adsk.fusion.Component,
    _face: adsk.fusion.BRepFace,
    edge: adsk.fusion.BRepEdge,
    inputs: adsk.core.CommandInputs,
) -> None:
    """Apply a constant-radius fillet/roundover to ``edge``."""
    radius = base.get_val(inputs, "jointWidth")
    edges = adsk.core.ObjectCollection.create()
    edges.add(edge)
    fillets = comp.features.filletFeatures
    f_in = fillets.createInput()
    f_in.addConstantRadiusEdgeSet(
        edges, adsk.core.ValueInput.createByReal(radius), True
    )
    fillets.add(f_in)
