"""Cabinetry drilling presets: Shelf Pin Holes and 35mm European Hinge Cups."""

import adsk.core
import adsk.fusion

import joinery_tools
from joinery import base


def execute_edge_bore_row(
    comp: adsk.fusion.Component,
    face: adsk.fusion.BRepFace,
    edge: adsk.fusion.BRepEdge,
    inputs: adsk.core.CommandInputs,
    name: str,
) -> None:
    """Drill evenly spaced blind bores parallel to ``edge`` on ``face``."""
    sketch = comp.sketches.add(face)
    bounds = base.face_bounds_2d(sketch, face)
    p0 = sketch.modelToSketchSpace(edge.startVertex.geometry)
    p1 = sketch.modelToSketchSpace(edge.endVertex.geometry)
    centers_2d = joinery_tools.compute_edge_line_centers(
        bounds,
        (p0.x, p0.y),
        (p1.x, p1.y),
        count=base.get_int(inputs, "holeCount"),
        setback=base.get_val(inputs, "jointOffset"),
        end_inset=base.get_val(inputs, "holeInset"),
    )
    centers_3d = [
        sketch.sketchToModelSpace(adsk.core.Point3D.create(cx, cy, 0.0))
        for cx, cy in centers_2d
    ]
    sketch.deleteMe()
    base.cut_circles_on_plane(
        comp,
        face,
        centers_3d,
        base.get_val(inputs, "holeDia"),
        base.get_val(inputs, "jointDepth"),
        name,
    )
