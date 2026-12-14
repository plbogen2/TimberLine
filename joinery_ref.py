"""Reference-board projection and auto-sizing helpers for Add Joinery."""

import adsk.core
import adsk.fusion

import joinery_tools
from joinery import base as joinery_base


def project_body_bounds_2d(
    sketch: adsk.fusion.Sketch, body
) -> joinery_tools.Rect2D:
    bb = body.boundingBox
    us, vs = [], []
    for x in (bb.minPoint.x, bb.maxPoint.x):
        for y in (bb.minPoint.y, bb.maxPoint.y):
            for z in (bb.minPoint.z, bb.maxPoint.z):
                pt = sketch.modelToSketchSpace(adsk.core.Point3D.create(x, y, z))
                us.append(pt.x)
                vs.append(pt.y)
    return (min(us), min(vs), max(us), max(vs))


def face_plane_basis(face):
    """Return ``(origin, u_dir, v_dir, normal)`` for a planar BRepFace, or None."""
    geom = getattr(face, "geometry", None)
    plane = adsk.core.Plane.cast(geom) if geom is not None else None
    if plane is None:
        return None
    return (plane.origin, plane.uDirection, plane.vDirection, plane.normal)


def project_pt_on_basis(pt, basis):
    origin, u_dir, v_dir, normal = basis
    dx = pt.x - origin.x
    dy = pt.y - origin.y
    dz = pt.z - origin.z
    return (
        dx * u_dir.x + dy * u_dir.y + dz * u_dir.z,
        dx * v_dir.x + dy * v_dir.y + dz * v_dir.z,
        dx * normal.x + dy * normal.y + dz * normal.z,
    )


def project_body_on_basis(body, basis):
    bb = body.boundingBox
    r_us, r_vs, r_zs = [], [], []
    for x in (bb.minPoint.x, bb.maxPoint.x):
        for y in (bb.minPoint.y, bb.maxPoint.y):
            for z in (bb.minPoint.z, bb.maxPoint.z):
                u, v, zn = project_pt_on_basis(adsk.core.Point3D.create(x, y, z), basis)
                r_us.append(u)
                r_vs.append(v)
                r_zs.append(zn)
    return (min(r_us), min(r_vs), max(r_us), max(r_vs)), r_zs


def compute_ref_params_on_face(face, ref_body, edge=None):
    """Compute ``(offset_cm, width_cm, ref_depth_cm)`` without mutating the timeline."""
    basis = face_plane_basis(face)
    if basis is None:
        return None
    f_us, f_vs = [], []
    for i in range(face.vertices.count):
        u, v, _ = project_pt_on_basis(face.vertices.item(i).geometry, basis)
        f_us.append(u)
        f_vs.append(v)
    bounds = (min(f_us), min(f_vs), max(f_us), max(f_vs))

    ref_bounds, r_zs = project_body_on_basis(ref_body, basis)
    depth = -min(r_zs)
    if depth <= 1e-4:
        depth = max(0.0, max(r_zs) - min(r_zs))

    if edge is not None:
        u0, v0, _ = project_pt_on_basis(edge.startVertex.geometry, basis)
        u1, v1, _ = project_pt_on_basis(edge.endVertex.geometry, basis)
        off, w = joinery_tools.compute_board_reference_params(
            bounds, (u0, v0), (u1, v1), ref_bounds
        )
        return (off, w, depth)

    candidates = []
    for i in range(face.edges.count):
        e = face.edges.item(i)
        u0, v0, _ = project_pt_on_basis(e.startVertex.geometry, basis)
        u1, v1, _ = project_pt_on_basis(e.endVertex.geometry, basis)
        candidates.append((e, (u0, v0), (u1, v1)))
    if not candidates:
        return (0.0, 0.0, depth)
    _, off, w = joinery_tools.pick_best_reference_edge(bounds, candidates, ref_bounds)
    return (off, w, depth)


def resolve_edge_for_reference(
    sketch: adsk.fusion.Sketch,
    face: adsk.fusion.BRepFace,
    bounds: joinery_tools.Rect2D,
    ref_bounds: joinery_tools.Rect2D,
):
    candidates = []
    for i in range(face.edges.count):
        e = face.edges.item(i)
        p0 = sketch.modelToSketchSpace(e.startVertex.geometry)
        p1 = sketch.modelToSketchSpace(e.endVertex.geometry)
        candidates.append((e, (p0.x, p0.y), (p1.x, p1.y)))
    if not candidates:
        return (None, 0.0, 0.0)
    return joinery_tools.pick_best_reference_edge(bounds, candidates, ref_bounds)


def _apply_mortise_or_bridle_ref(inputs, jt: str, face, ref_body, ref_depth_cm: float) -> None:
    basis = face_plane_basis(face)
    if basis is None:
        return
    f_us, f_vs = [], []
    for i in range(face.vertices.count):
        u, v, _ = project_pt_on_basis(face.vertices.item(i).geometry, basis)
        f_us.append(u)
        f_vs.append(v)
    fu0, fv0, fu1, fv1 = min(f_us), min(f_vs), max(f_us), max(f_vs)
    (ru0, rv0, ru1, rv1), _ = project_body_on_basis(ref_body, basis)
    u_span = max(0.0, ru1 - ru0)
    v_span = max(0.0, rv1 - rv0)
    thick_cm, long_cm = (u_span, v_span) if u_span <= v_span else (v_span, u_span)
    if thick_cm > 0:
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth")).value = thick_cm
    if jt == "Mortise":
        if long_cm > 0:
            adsk.core.ValueCommandInput.cast(inputs.itemById("tenonWidth")).value = long_cm
        if ref_depth_cm > 1e-4:
            adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = ref_depth_cm
        du = 0.5 * (ru0 + ru1) - 0.5 * (fu0 + fu1)
        dv = 0.5 * (rv0 + rv1) - 0.5 * (fv0 + fv1)
        off_along, off_across = (du, dv) if (fu1 - fu0) >= (fv1 - fv0) else (dv, du)
        off_u_in = adsk.core.ValueCommandInput.cast(inputs.itemById("faceOffsetU"))
        off_v_in = adsk.core.ValueCommandInput.cast(inputs.itemById("faceOffsetV"))
        if off_u_in:
            off_u_in.value = off_along
        if off_v_in:
            off_v_in.value = off_across
    elif long_cm > 0:
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = long_cm


def apply_board_reference(
    inputs: adsk.core.CommandInputs, board_ref_joints: set
) -> None:
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return
    jt = adsk.core.DropDownCommandInput.cast(
        inputs.itemById("jointType")
    ).selectedItem.name
    if jt not in board_ref_joints:
        return

    face_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointFace"))
    edge_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointEdge"))
    ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
    if (
        not face_sel
        or not ref_sel
        or face_sel.selectionCount == 0
        or ref_sel.selectionCount == 0
    ):
        return

    face = adsk.fusion.BRepFace.cast(face_sel.selection(0).entity)
    ref_body = ref_sel.selection(0).entity
    edge = (
        adsk.fusion.BRepEdge.cast(edge_sel.selection(0).entity)
        if edge_sel and edge_sel.selectionCount > 0
        else None
    )
    if edge is not None and getattr(edge, "body", None) not in (None, face.body):
        edge = None

    pure = compute_ref_params_on_face(face, ref_body, edge=edge)
    if pure is not None:
        offset_cm, width_cm, ref_depth_cm = pure
    else:
        comp = joinery_base.target_component_for_face(design, face)
        sketch = comp.sketches.add(face)
        bounds = joinery_base.face_bounds_2d(sketch, face)
        ref_bounds = project_body_bounds_2d(sketch, ref_body)
        ref_depth_cm = joinery_base.measure_body_depth_into_face(
            sketch, ref_body, fallback_span=True
        )
        if edge is not None:
            p0 = sketch.modelToSketchSpace(edge.startVertex.geometry)
            p1 = sketch.modelToSketchSpace(edge.endVertex.geometry)
            offset_cm, width_cm = joinery_tools.compute_board_reference_params(
                bounds, (p0.x, p0.y), (p1.x, p1.y), ref_bounds
            )
        else:
            _, offset_cm, width_cm = resolve_edge_for_reference(
                sketch, face, bounds, ref_bounds
            )
        sketch.deleteMe()

    if jt in ("Mortise", "Bridle (Open Mortise)"):
        _apply_mortise_or_bridle_ref(inputs, jt, face, ref_body, ref_depth_cm)
        return

    if width_cm > 0:
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth")).value = width_cm
    if ref_depth_cm > 1e-4:
        depth_cm = 0.5 * ref_depth_cm if jt == "Half-Lap" else ref_depth_cm
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = depth_cm
    if jt in ("Dado / Groove", "Stopped Dado (Blind)", "Half-Lap"):
        off_in = adsk.core.ValueCommandInput.cast(inputs.itemById("jointOffset"))
        off_in.value = offset_cm
        if jt == "Half-Lap" and offset_cm > 1e-4:
            off_in.name = "Offset from Edge"
            off_in.isVisible = True
