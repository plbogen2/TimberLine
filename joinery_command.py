"""Autodesk Fusion command: Add Joinery (delegates to joinery/ technique modules)."""

import os
import traceback
from typing import Dict, List, Tuple

import adsk.core
import adsk.fusion

import fusion_ui
import joinery
import joinery_tools
import operation_log
from joinery import base as joinery_base

JOINERY_CMD_ID = "TimberLineJoineryCmd"
JOINERY_CMD_NAME = "Add Joinery"
JOINERY_CMD_DESC = (
    "Cut common woodworking joints (Rabbet, Dado, Half-Lap, Tenon, Mortise, "
    "15° Pocket Holes, Dowel Holes) into existing lumber or sheet stock."
)

JOINT_TYPES = [
    "Rabbet",
    "Dado / Groove",
    "Sliding Dovetail",
    "Half-Lap",
    "Housing / Dado (2-Board)",
    "Scarf Joint",
    "Birdsmouth Notch",
    "Tenon",
    "Mortise",
    "Bridle (Open Mortise)",
    "Tongue (Edge)",
    "Groove / Spline",
    "Box Joint (Even Slots)",
    "Box Joint (Odd Slots)",
    "Dovetail (Tails)",
    "Dovetail (Pins)",
    "Bowtie / Butterfly Key",
    "Biscuit Slot",
    "Pocket Holes (15°)",
    "Dowel Holes",
]

_EDGE_REQUIRED_JOINTS = set(joinery.EDGE_JOINTS.keys())
_BOARD_REF_JOINTS = {
    "Rabbet",
    "Dado / Groove",
    "Half-Lap",
    "Mortise",
    "Bridle (Open Mortise)",
}
_TWO_BOARD_JOINTS = set(joinery.TWO_BOARD_JOINTS.keys())

_BISCUIT_PRESETS: Dict[str, Tuple[str, str, str]] = {
    '#20 (2-1/4" x 5/32" x 1/2")': ("2.25 in", "0.157 in", "0.472 in"),
    '#10 (2-1/8" x 5/32" x 3/8")': ("2.125 in", "0.157 in", "0.394 in"),
    '#0 (1-7/8" x 5/32" x 5/16")': ("1.875 in", "0.157 in", "0.315 in"),
    "Custom": ("", "", ""),
}

_ALL_PARAM_INPUT_IDS = (
    "jointWidth",
    "jointDepth",
    "jointOffset",
    "tenonThick",
    "tenonWidth",
    "tenonLength",
    "holeCount",
    "holeDia",
    "pilotDia",
    "holeInset",
    "dovetailAngle",
)

_JOINT_UI_CONFIG: Dict[str, List[Tuple[str, str, str]]] = {
    "Rabbet": [
        ("jointWidth", "Width", "0.5 in"),
        ("jointDepth", "Depth", "0.375 in"),
    ],
    "Dado / Groove": [
        ("jointOffset", "Offset from Edge", "6 in"),
        ("jointWidth", "Dado Width", "23/32 in"),
        ("jointDepth", "Depth", "0.375 in"),
    ],
    "Sliding Dovetail": [
        ("jointOffset", "Offset from Center", "0 in"),
        ("jointWidth", "Neck Width", "0.75 in"),
        ("jointDepth", "Depth / Height", "0.375 in"),
        ("dovetailAngle", "Dovetail Angle", "10 deg"),
    ],
    "Half-Lap": [
        ("jointWidth", "Lap Length", "3.5 in"),
        ("jointDepth", "Depth", "0.75 in"),
    ],
    "Housing / Dado (2-Board)": [],
    "Scarf Joint": [
        ("jointWidth", "Scarf Length", "6 in"),
        ("jointDepth", "Cut Depth", "1.5 in"),
    ],
    "Birdsmouth Notch": [
        ("jointOffset", "Offset from End", "4 in"),
        ("jointWidth", "Seat Length", "3.5 in"),
        ("tenonWidth", "Plumb Depth", "1.5 in"),
        ("jointDepth", "Board Thickness", "1.5 in"),
    ],
    "Tenon": [
        ("tenonThick", "Tenon Thickness", "0.5 in"),
        ("tenonWidth", "Tenon Width", "2.5 in"),
        ("tenonLength", "Tenon Length", "1.5 in"),
    ],
    "Mortise": [
        ("jointWidth", "Mortise Width", "0.5 in"),
        ("tenonWidth", "Mortise Length", "2.5 in"),
        ("jointDepth", "Mortise Depth", "1.625 in"),
    ],
    "Bridle (Open Mortise)": [
        ("jointWidth", "Slot Width", "0.5 in"),
        ("jointDepth", "Slot Depth", "1.5 in"),
    ],
    "Tongue (Edge)": [
        ("jointWidth", "Tongue Thickness", "0.25 in"),
        ("jointDepth", "Tongue Length", "0.375 in"),
    ],
    "Groove / Spline": [
        ("jointWidth", "Groove Width", "0.25 in"),
        ("jointDepth", "Groove Depth", "0.375 in"),
    ],
    "Box Joint (Even Slots)": [
        ("jointWidth", "Finger Width", "0.5 in"),
        ("jointDepth", "Finger Depth", "0.75 in"),
    ],
    "Box Joint (Odd Slots)": [
        ("jointWidth", "Finger Width", "0.5 in"),
        ("jointDepth", "Finger Depth", "0.75 in"),
    ],
    "Dovetail (Tails)": [
        ("holeCount", "Tail Count", ""),
        ("jointDepth", "Board Thickness", "0.75 in"),
    ],
    "Dovetail (Pins)": [
        ("holeCount", "Pin Count", ""),
        ("jointDepth", "Board Thickness", "0.75 in"),
    ],
    "Bowtie / Butterfly Key": [
        ("jointWidth", "Bowtie Width", "1.0 in"),
        ("tenonWidth", "Bowtie Length", "2.5 in"),
        ("jointDepth", "Pocket Depth", "0.375 in"),
    ],
    "Biscuit Slot": [
        ("holeCount", "Slot Count", ""),
        ("holeInset", "End Inset", ""),
        ("jointWidth", "Slot Length", "2.25 in"),
        ("holeDia", "Slot Thickness", "0.157 in"),
        ("jointDepth", "Slot Depth", "0.472 in"),
    ],
    "Pocket Holes (15°)": [
        ("holeCount", "Hole Count", ""),
        ("jointOffset", "Setback from Edge", "1.25 in"),
        ("holeInset", "End Inset", ""),
        ("holeDia", "Pocket Dia", "0.375 in"),
        ("pilotDia", "Pilot Dia", ""),
        ("jointDepth", "Pocket Depth", "1.0 in"),
    ],
    "Dowel Holes": [
        ("holeCount", "Hole Count", ""),
        ("holeDia", "Dowel Dia", "0.375 in"),
        ("jointDepth", "Hole Depth", "0.75 in"),
        ("holeInset", "End Inset", ""),
    ],
}


def _project_body_bounds_2d(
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


def _hint_for_joint(jt: str) -> str:
    if jt == "Sliding Dovetail":
        return "1) Target Face\n2) Pick Along/Across, Slot (Negative) or Dovetail (Positive), and Angle"
    if jt in _TWO_BOARD_JOINTS:
        return "1) Target Board (to cut)\n2) Reference Board (overlapping board)"
    if jt in ("Mortise", "Bridle (Open Mortise)"):
        return (
            "1) Target Face to cut\n"
            "2) Optional: Reference Board to auto-size pocket width & length"
        )
    if jt in _BOARD_REF_JOINTS:
        return (
            "1) Target Face to cut\n"
            "2) Reference Board (auto-fits width & depth) OR Reference Edge"
        )
    if jt in _EDGE_REQUIRED_JOINTS:
        return "1) Target Face to cut\n2) Reference Edge to run along"
    return "1) Target Face to cut"


def _face_plane_basis(face):
    """Return ``(origin, u_dir, v_dir, normal)`` for a planar BRepFace, or None."""
    geom = getattr(face, "geometry", None)
    plane = adsk.core.Plane.cast(geom) if geom is not None else None
    if plane is None:
        return None
    return (plane.origin, plane.uDirection, plane.vDirection, plane.normal)


def _project_pt_on_basis(pt, basis):
    origin, u_dir, v_dir, normal = basis
    dx = pt.x - origin.x
    dy = pt.y - origin.y
    dz = pt.z - origin.z
    return (
        dx * u_dir.x + dy * u_dir.y + dz * u_dir.z,
        dx * v_dir.x + dy * v_dir.y + dz * v_dir.z,
        dx * normal.x + dy * normal.y + dz * normal.z,
    )


def _compute_ref_params_on_face(face, ref_body, edge=None):
    """Compute ``(offset_cm, width_cm, ref_depth_cm)`` without mutating the timeline."""
    basis = _face_plane_basis(face)
    if basis is None:
        return None
    f_us, f_vs = [], []
    for i in range(face.vertices.count):
        u, v, _ = _project_pt_on_basis(face.vertices.item(i).geometry, basis)
        f_us.append(u)
        f_vs.append(v)
    bounds = (min(f_us), min(f_vs), max(f_us), max(f_vs))

    bb = ref_body.boundingBox
    r_us, r_vs, r_zs = [], [], []
    for x in (bb.minPoint.x, bb.maxPoint.x):
        for y in (bb.minPoint.y, bb.maxPoint.y):
            for z in (bb.minPoint.z, bb.maxPoint.z):
                u, v, zn = _project_pt_on_basis(adsk.core.Point3D.create(x, y, z), basis)
                r_us.append(u)
                r_vs.append(v)
                r_zs.append(zn)
    ref_bounds = (min(r_us), min(r_vs), max(r_us), max(r_vs))
    depth = -min(r_zs)
    if depth <= 1e-4:
        depth = max(0.0, max(r_zs) - min(r_zs))

    if edge is not None:
        u0, v0, _ = _project_pt_on_basis(edge.startVertex.geometry, basis)
        u1, v1, _ = _project_pt_on_basis(edge.endVertex.geometry, basis)
        off, w = joinery_tools.compute_board_reference_params(
            bounds, (u0, v0), (u1, v1), ref_bounds
        )
        return (off, w, depth)

    candidates = []
    for i in range(face.edges.count):
        e = face.edges.item(i)
        u0, v0, _ = _project_pt_on_basis(e.startVertex.geometry, basis)
        u1, v1, _ = _project_pt_on_basis(e.endVertex.geometry, basis)
        candidates.append((e, (u0, v0), (u1, v1)))
    if not candidates:
        return (0.0, 0.0, depth)
    _, off, w = joinery_tools.pick_best_reference_edge(bounds, candidates, ref_bounds)
    return (off, w, depth)


def _measure_ref_depth_into_face(sketch: adsk.fusion.Sketch, ref_body) -> float:
    bb = ref_body.boundingBox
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
    return max(0.0, max(zs) - min(zs))


def _resolve_edge_for_reference(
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


def _apply_board_reference(inputs: adsk.core.CommandInputs) -> None:
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return
    jt = adsk.core.DropDownCommandInput.cast(
        inputs.itemById("jointType")
    ).selectedItem.name
    if jt not in _BOARD_REF_JOINTS:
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

    pure = _compute_ref_params_on_face(face, ref_body, edge=edge)
    if pure is not None:
        offset_cm, width_cm, ref_depth_cm = pure
    else:
        comp = joinery_base.target_component_for_face(design, face)
        sketch = comp.sketches.add(face)
        bounds = joinery_base.face_bounds_2d(sketch, face)
        ref_bounds = _project_body_bounds_2d(sketch, ref_body)
        ref_depth_cm = _measure_ref_depth_into_face(sketch, ref_body)
        if edge is not None:
            p0 = sketch.modelToSketchSpace(edge.startVertex.geometry)
            p1 = sketch.modelToSketchSpace(edge.endVertex.geometry)
            offset_cm, width_cm = joinery_tools.compute_board_reference_params(
                bounds, (p0.x, p0.y), (p1.x, p1.y), ref_bounds
            )
        else:
            _, offset_cm, width_cm = _resolve_edge_for_reference(
                sketch, face, bounds, ref_bounds
            )
        sketch.deleteMe()

    if jt in ("Mortise", "Bridle (Open Mortise)"):
        basis = _face_plane_basis(face)
        if basis is not None:
            bb = ref_body.boundingBox
            r_us, r_vs = [], []
            for x in (bb.minPoint.x, bb.maxPoint.x):
                for y in (bb.minPoint.y, bb.maxPoint.y):
                    for z in (bb.minPoint.z, bb.maxPoint.z):
                        u, v, _ = _project_pt_on_basis(adsk.core.Point3D.create(x, y, z), basis)
                        r_us.append(u)
                        r_vs.append(v)
            u_span = max(0.0, max(r_us) - min(r_us))
            v_span = max(0.0, max(r_vs) - min(r_vs))
            thick_cm, long_cm = (u_span, v_span) if u_span <= v_span else (v_span, u_span)
            if thick_cm > 0:
                adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth")).value = thick_cm
            if jt == "Mortise":
                if long_cm > 0:
                    adsk.core.ValueCommandInput.cast(inputs.itemById("tenonWidth")).value = long_cm
                if ref_depth_cm > 1e-4:
                    adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = ref_depth_cm
            elif long_cm > 0:
                adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = long_cm
        return

    if width_cm > 0:
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth")).value = width_cm
    if ref_depth_cm > 1e-4:
        depth_cm = 0.5 * ref_depth_cm if jt == "Half-Lap" else ref_depth_cm
        adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).value = depth_cm
    if jt in ("Dado / Groove", "Half-Lap"):
        off_in = adsk.core.ValueCommandInput.cast(inputs.itemById("jointOffset"))
        off_in.value = offset_cm
        if jt == "Half-Lap" and offset_cm > 1e-4:
            off_in.name = "Offset from Edge"
            off_in.isVisible = True


def _execute_joinery(inputs: adsk.core.CommandInputs) -> None:
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not design:
        return

    jt = adsk.core.DropDownCommandInput.cast(
        inputs.itemById("jointType")
    ).selectedItem.name

    if jt in joinery.TWO_BOARD_JOINTS:
        joinery.TWO_BOARD_JOINTS[jt](design, inputs)
        return

    face_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointFace"))
    if not face_sel or face_sel.selectionCount == 0:
        return
    face = adsk.fusion.BRepFace.cast(face_sel.selection(0).entity)
    comp = joinery_base.target_component_for_face(design, face)

    if jt in joinery.EDGE_JOINTS:
        edge_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointEdge"))
        edge = (
            adsk.fusion.BRepEdge.cast(edge_sel.selection(0).entity)
            if edge_sel and edge_sel.selectionCount > 0
            else None
        )
        foreign_body = None
        if edge is not None and getattr(edge, "body", None) not in (None, face.body):
            foreign_body = edge.body
            edge = None
        if edge is None and jt in _BOARD_REF_JOINTS:
            ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
            ref_body = (
                ref_sel.selection(0).entity
                if ref_sel and ref_sel.selectionCount > 0
                else foreign_body
            )
            if ref_body is not None:
                sk = comp.sketches.add(face)
                bounds = joinery_base.face_bounds_2d(sk, face)
                ref_bounds = _project_body_bounds_2d(sk, ref_body)
                edge, _, _ = _resolve_edge_for_reference(sk, face, bounds, ref_bounds)
                sk.deleteMe()
        if edge is None:
            return
        joinery.EDGE_JOINTS[jt](comp, face, edge, inputs)
        return

    if jt in joinery.FACE_JOINTS:
        joinery.FACE_JOINTS[jt](comp, face, inputs)


class JoineryExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.CommandEventArgs):
        try:
            _execute_joinery(args.command.commandInputs)
            jt = adsk.core.DropDownCommandInput.cast(
                args.command.commandInputs.itemById("jointType")
            ).selectedItem.name
            operation_log.SESSION_LOG.record("Add Joinery", jt)
        except Exception:
            ui = adsk.core.Application.get().userInterface
            if ui:
                ui.messageBox(f"Failed to add joinery:\n{traceback.format_exc()}")


class JoineryPreviewHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.CommandEventArgs):
        try:
            _execute_joinery(args.command.commandInputs)
            args.isValidResult = True
        except Exception as exc:
            hint_box = adsk.core.TextBoxCommandInput.cast(
                args.command.commandInputs.itemById("joineryHint")
            )
            if hint_box:
                hint_box.text = f"Preview error: {exc}"


class JoineryInputChangedHandler(adsk.core.InputChangedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.InputChangedEventArgs):
        try:
            inputs = args.inputs
            changed_id = args.input.id
            if changed_id in ("refBoard", "jointEdge", "jointFace"):
                _apply_board_reference(inputs)
                return
            if changed_id == "biscuitSize":
                preset_name = adsk.core.DropDownCommandInput.cast(args.input).selectedItem.name
                w_expr, t_expr, d_expr = _BISCUIT_PRESETS.get(preset_name, ("", "", ""))
                if w_expr:
                    adsk.core.ValueCommandInput.cast(inputs.itemById("jointWidth")).expression = w_expr
                    adsk.core.ValueCommandInput.cast(inputs.itemById("holeDia")).expression = t_expr
                    adsk.core.ValueCommandInput.cast(inputs.itemById("jointDepth")).expression = d_expr
                return
            if changed_id != "jointType":
                return
            jt = adsk.core.DropDownCommandInput.cast(args.input).selectedItem.name

            hint_box = adsk.core.TextBoxCommandInput.cast(inputs.itemById("joineryHint"))
            if hint_box:
                hint_box.text = _hint_for_joint(jt)

            face_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointFace"))
            if face_sel:
                face_sel.isVisible = jt not in _TWO_BOARD_JOINTS

            edge_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointEdge"))
            edge_sel.isVisible = jt in _EDGE_REQUIRED_JOINTS

            tgt_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("targetBoard"))
            if tgt_sel:
                tgt_sel.isVisible = jt in _TWO_BOARD_JOINTS

            ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
            if ref_sel:
                ref_sel.isVisible = jt in _BOARD_REF_JOINTS or jt in _TWO_BOARD_JOINTS

            biscuit_dd = adsk.core.DropDownCommandInput.cast(inputs.itemById("biscuitSize"))
            if biscuit_dd:
                biscuit_dd.isVisible = jt == "Biscuit Slot"

            dt_dir = adsk.core.DropDownCommandInput.cast(inputs.itemById("dovetailDir"))
            if dt_dir:
                dt_dir.isVisible = jt == "Sliding Dovetail"
            dt_pol = adsk.core.DropDownCommandInput.cast(inputs.itemById("dovetailPolarity"))
            if dt_pol:
                dt_pol.isVisible = jt == "Sliding Dovetail"

            for input_id in _ALL_PARAM_INPUT_IDS:
                inputs.itemById(input_id).isVisible = False

            for input_id, label, expr in _JOINT_UI_CONFIG.get(jt, []):
                ctrl = inputs.itemById(input_id)
                if label:
                    ctrl.name = label
                if expr:
                    adsk.core.ValueCommandInput.cast(ctrl).expression = expr
                ctrl.isVisible = True

            _apply_board_reference(inputs)
        except Exception:
            pass


class JoineryValidateHandler(adsk.core.ValidateInputsEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args: adsk.core.ValidateInputsEventArgs):
        try:
            inputs = args.inputs
            jt = adsk.core.DropDownCommandInput.cast(
                inputs.itemById("jointType")
            ).selectedItem.name
            if jt in _TWO_BOARD_JOINTS:
                tgt_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("targetBoard"))
                ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
                args.areInputsValid = bool(
                    tgt_sel and ref_sel and tgt_sel.selectionCount > 0 and ref_sel.selectionCount > 0
                )
                return

            face_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointFace"))
            if not face_sel or face_sel.selectionCount == 0:
                args.areInputsValid = False
                return
            if jt in _EDGE_REQUIRED_JOINTS:
                edge_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("jointEdge"))
                ref_sel = adsk.core.SelectionCommandInput.cast(inputs.itemById("refBoard"))
                has_edge = bool(edge_sel and edge_sel.selectionCount > 0)
                has_ref = bool(
                    jt in _BOARD_REF_JOINTS and ref_sel and ref_sel.selectionCount > 0
                )
                if not has_edge and not has_ref:
                    args.areInputsValid = False
                    return
            args.areInputsValid = True
        except Exception:
            args.areInputsValid = False


class JoineryCommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self, handlers: list):
        super().__init__()
        self._handlers = handlers

    def notify(self, args: adsk.core.CommandCreatedEventArgs):
        try:
            cmd = args.command
            if hasattr(cmd, "setDialogInitialSize"):
                cmd.setDialogInitialSize(420, 500)
            if hasattr(cmd, "setDialogMinimumSize"):
                cmd.setDialogMinimumSize(360, 380)
            inputs = cmd.commandInputs

            jt_dd = inputs.addDropDownCommandInput(
                "jointType", "Joint Type", adsk.core.DropDownStyles.TextListDropDownStyle
            )
            for idx, jt in enumerate(JOINT_TYPES):
                jt_dd.listItems.add(jt, idx == 0, "")

            inputs.addTextBoxCommandInput(
                "joineryHint", "How to Use", _hint_for_joint(JOINT_TYPES[0]), 3, True
            )

            face_sel = inputs.addSelectionInput(
                "jointFace", "Target Face", "Select the planar face to cut"
            )
            face_sel.addSelectionFilter("PlanarFaces")
            face_sel.setSelectionLimits(0, 1)

            tgt_sel = inputs.addSelectionInput(
                "targetBoard", "Target Board", "Select the board to cut into"
            )
            tgt_sel.addSelectionFilter("Bodies")
            tgt_sel.setSelectionLimits(0, 1)
            tgt_sel.isVisible = False

            ref_sel = inputs.addSelectionInput(
                "refBoard",
                "Reference Board",
                "Optional: select mating board to auto-size width & depth",
            )
            ref_sel.addSelectionFilter("Bodies")
            ref_sel.setSelectionLimits(0, 1)

            edge_sel = inputs.addSelectionInput(
                "jointEdge", "Reference Edge", "Optional if Reference Board is picked"
            )
            edge_sel.addSelectionFilter("Edges")
            edge_sel.setSelectionLimits(0, 1)

            inputs.addValueInput(
                "jointOffset", "Offset from Edge", "in", adsk.core.ValueInput.createByString("6 in")
            ).isVisible = False
            inputs.addValueInput(
                "jointWidth", "Width", "in", adsk.core.ValueInput.createByString("0.5 in")
            )
            inputs.addValueInput(
                "jointDepth", "Depth", "in", adsk.core.ValueInput.createByString("0.375 in")
            )
            inputs.addValueInput(
                "tenonThick", "Tenon Thickness", "in", adsk.core.ValueInput.createByString("0.5 in")
            ).isVisible = False
            inputs.addValueInput(
                "tenonWidth", "Tenon Width", "in", adsk.core.ValueInput.createByString("2.5 in")
            ).isVisible = False
            inputs.addValueInput(
                "tenonLength", "Tenon Length", "in", adsk.core.ValueInput.createByString("1.5 in")
            ).isVisible = False
            inputs.addIntegerSpinnerCommandInput(
                "holeCount", "Hole Count", 1, 12, 1, 2
            ).isVisible = False
            biscuit_dd = inputs.addDropDownCommandInput(
                "biscuitSize", "Biscuit Size", adsk.core.DropDownStyles.TextListDropDownStyle
            )
            for idx, b_name in enumerate(_BISCUIT_PRESETS):
                biscuit_dd.listItems.add(b_name, idx == 0, "")
            biscuit_dd.isVisible = False

            dt_dir = inputs.addDropDownCommandInput(
                "dovetailDir", "Direction", adsk.core.DropDownStyles.TextListDropDownStyle
            )
            dt_dir.listItems.add("Along Face (Long)", True, "")
            dt_dir.listItems.add("Across Face (Short)", False, "")
            dt_dir.isVisible = False

            dt_pol = inputs.addDropDownCommandInput(
                "dovetailPolarity", "Profile Type", adsk.core.DropDownStyles.TextListDropDownStyle
            )
            dt_pol.listItems.add("Slot (Negative / Cut)", True, "")
            dt_pol.listItems.add("Dovetail (Positive / Cut Sides)", False, "")
            dt_pol.isVisible = False

            inputs.addValueInput(
                "dovetailAngle", "Dovetail Angle", "deg", adsk.core.ValueInput.createByString("10 deg")
            ).isVisible = False
            inputs.addValueInput(
                "holeDia", "Pocket Dia", "in", adsk.core.ValueInput.createByString("0.375 in")
            ).isVisible = False
            inputs.addValueInput(
                "pilotDia", "Pilot Dia", "in", adsk.core.ValueInput.createByString("0.15625 in")
            ).isVisible = False
            inputs.addValueInput(
                "holeInset", "Edge Inset", "in", adsk.core.ValueInput.createByString("0.75 in")
            ).isVisible = False

            on_exec = JoineryExecuteHandler()
            cmd.execute.add(on_exec)
            self._handlers.append(on_exec)

            on_prev = JoineryPreviewHandler()
            cmd.executePreview.add(on_prev)
            self._handlers.append(on_prev)

            on_chg = JoineryInputChangedHandler()
            cmd.inputChanged.add(on_chg)
            self._handlers.append(on_chg)

            on_val = JoineryValidateHandler()
            cmd.validateInputs.add(on_val)
            self._handlers.append(on_val)
        except Exception:
            ui = adsk.core.Application.get().userInterface
            if ui:
                ui.messageBox(
                    f"Failed to initialize Add Joinery dialog:\n{traceback.format_exc()}"
                )


def register_joinery_command(
    ui: adsk.core.UserInterface,
    panel_id: str,
    addin_dir: str,
    handlers: list,
) -> None:
    fusion_ui.register_panel_command(
        ui=ui,
        panel_id=panel_id,
        cmd_id=JOINERY_CMD_ID,
        cmd_name=JOINERY_CMD_NAME,
        cmd_desc=JOINERY_CMD_DESC,
        resource_dir=os.path.join(addin_dir, "resources", "JoineryIcon"),
        created_handler_factory=lambda: JoineryCommandCreatedHandler(handlers),
        handlers=handlers,
    )


def unregister_joinery_command(ui: adsk.core.UserInterface, panel_id: str) -> None:
    fusion_ui.unregister_panel_command(ui, panel_id, JOINERY_CMD_ID)
