"""Real Autodesk Fusion E2E test suite (runnable via fusion-cad-mcp `execute` or Fusion Scripts).

Usage via fusion-cad-mcp `execute`:
    Paste or load this script and call `run(_ctx)`. It creates a temporary
    Fusion document, exercises TimberLine's real geometry commands, asserts
    bounding boxes and volumes, closes the temp document, and prints JSON.
"""

import json
import os
import sys
import traceback

import adsk.core
import adsk.fusion

_REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_DIR not in sys.path:
    sys.path.insert(0, _REPO_DIR)

import TimberLine  # noqa: E402
import attach_command  # noqa: E402
import corner_command  # noqa: E402
import joinery_command  # noqa: E402
import kerf_command  # noqa: E402
import kerf_planner  # noqa: E402
import lumber_catalog  # noqa: E402
import operation_log  # noqa: E402
import panel_command  # noqa: E402


class _FakeSelection:
    def __init__(self, entity):
        self.entity = entity


class _FakeInput:
    def __init__(self, value=None, selected_name=None, entities=None):
        self.value = value
        self._selected_name = selected_name
        self._entities = list(entities or [])
        self.isVisible = True
        self.isEnabled = True
        self.name = ""
        self.expression = ""

    @property
    def selectedItem(self):
        return type("_Item", (), {"name": self._selected_name})()

    @property
    def selectionCount(self):
        return len(self._entities)

    def selection(self, idx):
        return _FakeSelection(self._entities[idx])


class _FakeInputs:
    def __init__(self, mapping):
        self._map = mapping

    def itemById(self, key):
        return self._map.get(key)


def _dims_in(body: adsk.fusion.BRepBody):
    bb = body.boundingBox
    return sorted([
        lumber_catalog.cm_to_inches(bb.maxPoint.x - bb.minPoint.x),
        lumber_catalog.cm_to_inches(bb.maxPoint.y - bb.minPoint.y),
        lumber_catalog.cm_to_inches(bb.maxPoint.z - bb.minPoint.z),
    ])


def _largest_face_and_edge(body: adsk.fusion.BRepBody):
    best_face = max(body.faces, key=lambda f: f.area)
    best_edge = max(best_face.edges, key=lambda e: e.length)
    return best_face, best_edge


def _patch_input_casts():
    """Allow _FakeInput to pass adsk.core.*CommandInput.cast() in real Fusion."""
    cls_names = (
        "SelectionCommandInput",
        "DropDownCommandInput",
        "ValueCommandInput",
        "BoolValueCommandInput",
        "IntegerSpinnerCommandInput",
        "TextBoxCommandInput",
    )
    saved = {}
    for name in cls_names:
        cls = getattr(adsk.core, name, None)
        if cls is not None and hasattr(cls, "cast"):
            orig = cls.cast
            saved[name] = orig
            cls.cast = staticmethod(
                lambda obj, _orig=orig: obj if isinstance(obj, _FakeInput) else _orig(obj)
            )
    return saved


def _restore_input_casts(saved):
    for name, orig in saved.items():
        cls = getattr(adsk.core, name, None)
        if cls is not None:
            cls.cast = orig


def _run_all_checks(design: adsk.fusion.Design) -> list:
    saved_casts = _patch_input_casts()
    try:
        return _run_all_checks_inner(design)
    finally:
        _restore_input_casts(saved_casts)


def _run_all_checks_inner(design: adsk.fusion.Design) -> list:
    results = []
    root = design.rootComponent
    operation_log.SESSION_LOG.clear()

    # 1. Create Lumber (2x4 - 96 in) & Sheet Stock (3/4" Plywood - 24x48 in)
    TimberLine._build_stock({
        "is_sheet": False,
        "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
        "length_cm": lumber_catalog.inches_to_cm(96.0),
        "orientation": "Along X (+X)",
        "anchor": "Corner at Origin",
        "on_edge": True,
        "ease_edges": False,
        "new_component": False,
        "plane_entity": None,
    })
    stud = root.bRepBodies.item(root.bRepBodies.count - 1)
    d = _dims_in(stud)
    assert abs(d[0] - 1.5) < 0.02 and abs(d[1] - 3.5) < 0.02 and abs(d[2] - 96.0) < 0.02
    results.append({"test": "create_lumber_2x4", "passed": True, "dims_in": d})

    TimberLine._build_stock({
        "is_sheet": True,
        "sheet": lumber_catalog.SHEET_BY_NAME['3/4" Plywood'],
        "sheet_width_cm": lumber_catalog.inches_to_cm(24.0),
        "length_cm": lumber_catalog.inches_to_cm(48.0),
        "orientation": "Vertical (+Z)",
        "anchor": "Corner at Origin",
        "on_edge": False,
        "ease_edges": False,
        "new_component": False,
        "plane_entity": None,
    })
    sheet_body = root.bRepBodies.item(root.bRepBodies.count - 1)
    ds = _dims_in(sheet_body)
    assert abs(ds[1] - 24.0) < 0.02 and abs(ds[2] - 48.0) < 0.02
    results.append({"test": "create_sheet_plywood", "passed": True, "dims_in": ds})

    # 2. Attach Board (all 5 joint types + angled miter)
    for jt, angle_deg in [
        ("Butt (Flush)", 90.0),
        ("Half-Lap", 90.0),
        ("Rabbet", 90.0),
        ("Dado / Groove", 90.0),
        ("Miter", 90.0),
        ("Miter", 120.0),
    ]:
        TimberLine._build_stock({
            "is_sheet": False,
            "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
            "length_cm": lumber_catalog.inches_to_cm(36.0),
            "orientation": "Along X (+X)",
            "anchor": "Corner at Origin",
            "on_edge": True,
            "ease_edges": False,
            "new_component": False,
            "plane_entity": None,
        })
        attach_base = root.bRepBodies.item(root.bRepBodies.count - 1)
        face, edge = _largest_face_and_edge(attach_base)
        before_cnt = root.bRepBodies.count
        attach_inputs = _FakeInputs({
            "attachFace": _FakeInput(entities=[face]),
            "attachEdge": _FakeInput(entities=[edge]),
            "attachLumberSize": _FakeInput(selected_name=lumber_catalog.LUMBER_BY_NOMINAL["2x4"].label),
            "attachLength": _FakeInput(value=lumber_catalog.inches_to_cm(24.0)),
            "attachLengthMode": _FakeInput(selected_name="Exact Board Length"),
            "attachJointType": _FakeInput(selected_name=jt),
            "attachOnEdge": _FakeInput(value=True),
            "attachFlip": _FakeInput(value=False),
            "attachNewComp": _FakeInput(value=False),
            "attachJointDepth": _FakeInput(value=lumber_catalog.inches_to_cm(0.75)),
            "attachOffset": _FakeInput(value=lumber_catalog.inches_to_cm(2.0)),
            "attachOuterAngle": _FakeInput(value=angle_deg * (3.141592653589793 / 180.0)),
        })
        attach_command._execute_attach(attach_inputs, record_log=True)
        assert root.bRepBodies.count == before_cnt + 1
        new_b = root.bRepBodies.item(root.bRepBodies.count - 1)
        assert new_b.volume > 0
    results.append({"test": "attach_board_all_joints", "passed": True})

    # 3. Convert Corner (all 5 corner types)
    for c_jt in corner_command.corner_planner.CORNER_CONVERT_TYPES:
        TimberLine._build_stock({
            "is_sheet": False,
            "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
            "length_cm": lumber_catalog.inches_to_cm(36.0),
            "orientation": "Along X (+X)",
            "anchor": "Corner at Origin",
            "on_edge": True,
            "ease_edges": False,
            "new_component": False,
            "plane_entity": None,
        })
        ca = root.bRepBodies.item(root.bRepBodies.count - 1)
        TimberLine._build_stock({
            "is_sheet": False,
            "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
            "length_cm": lumber_catalog.inches_to_cm(36.0),
            "orientation": "Along Y (+Y)",
            "anchor": "Corner at Origin",
            "on_edge": True,
            "ease_edges": False,
            "new_component": False,
            "plane_entity": None,
        })
        cb = root.bRepBodies.item(root.bRepBodies.count - 1)
        va0, vb0 = ca.volume, cb.volume
        corner_inputs = _FakeInputs({
            "cornerBoardA": _FakeInput(entities=[ca]),
            "cornerBoardB": _FakeInput(entities=[cb]),
            "cornerJointType": _FakeInput(selected_name=c_jt),
            "cornerAxis": _FakeInput(selected_name="Auto (Thinnest)"),
            "cornerFingerWidth": _FakeInput(value=lumber_catalog.inches_to_cm(0.5)),
        })
        corner_command._execute_convert_corner(corner_inputs, record_log=True)
        assert ca.volume > 0 and cb.volume > 0
        assert ca.volume < va0 or cb.volume < vb0
    results.append({"test": "convert_corner_all_joints", "passed": True})

    # 4. Fill Panel between two boards
    rail_y = root.bRepBodies.item(root.bRepBodies.count - 1)
    before_panel = root.bRepBodies.count
    panel_inputs = _FakeInputs({
        "panelBoards": _FakeInput(entities=[stud, rail_y]),
        "panelSheetType": _FakeInput(selected_name=lumber_catalog.SHEET_BY_NAME['1/4" Plywood'].label),
        "panelDepth": _FakeInput(value=lumber_catalog.inches_to_cm(0.25)),
        "panelPlane": _FakeInput(selected_name="Auto (Opening Plane)"),
        "panelAlignment": _FakeInput(selected_name="Centered (Dado / Groove)"),
    })
    panel_command._execute_fill_panel(panel_inputs, record_log=True)
    assert root.bRepBodies.count == before_panel + 1
    results.append({"test": "fill_panel", "passed": True})

    # 5. Add Joinery — verify EVERY joint in JOINT_TYPES cuts cleanly
    verified_joints = []
    for jt in joinery_command.JOINT_TYPES:
        TimberLine._build_stock({
            "is_sheet": False,
            "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
            "length_cm": lumber_catalog.inches_to_cm(24.0),
            "orientation": "Along X (+X)",
            "anchor": "Corner at Origin",
            "on_edge": True,
            "ease_edges": False,
            "new_component": False,
            "plane_entity": None,
        })
        target_b = root.bRepBodies.item(root.bRepBodies.count - 1)
        j_face, j_edge = _largest_face_and_edge(target_b)
        v0 = target_b.volume
        ref_ent = []
        if jt == "Housing / Dado (2-Board)":
            TimberLine._build_stock({
                "is_sheet": False,
                "lumber": lumber_catalog.LUMBER_BY_NOMINAL["2x4"],
                "length_cm": lumber_catalog.inches_to_cm(24.0),
                "orientation": "Along Y (+Y)",
                "anchor": "Corner at Origin",
                "on_edge": True,
                "ease_edges": False,
                "new_component": False,
                "plane_entity": None,
            })
            ref_ent = [root.bRepBodies.item(root.bRepBodies.count - 1)]
        j_inputs = _FakeInputs({
            "jointType": _FakeInput(selected_name=jt),
            "jointFace": _FakeInput(entities=[j_face]),
            "jointEdge": _FakeInput(entities=[j_edge]),
            "targetBoard": _FakeInput(entities=[target_b]),
            "refBoard": _FakeInput(entities=ref_ent),
            "jointOffset": _FakeInput(value=lumber_catalog.inches_to_cm(3.0)),
            "jointWidth": _FakeInput(value=lumber_catalog.inches_to_cm(0.5)),
            "jointDepth": _FakeInput(value=lumber_catalog.inches_to_cm(0.25)),
            "tenonThick": _FakeInput(value=lumber_catalog.inches_to_cm(0.375)),
            "tenonWidth": _FakeInput(value=lumber_catalog.inches_to_cm(2.0)),
            "tenonLength": _FakeInput(value=lumber_catalog.inches_to_cm(1.0)),
            "holeCount": _FakeInput(value=3),
            "holeDia": _FakeInput(value=lumber_catalog.inches_to_cm(0.375)),
            "pilotDia": _FakeInput(value=lumber_catalog.inches_to_cm(0.15625)),
            "holeInset": _FakeInput(value=lumber_catalog.inches_to_cm(1.0)),
            "dovetailDir": _FakeInput(selected_name="Along Face (Long)"),
            "dovetailPolarity": _FakeInput(selected_name="Slot (Negative / Cut)"),
            "dovetailAngle": _FakeInput(value=0.174533),
        })
        joinery_command._execute_joinery(j_inputs)
        assert target_b.volume < v0 and target_b.volume > 0, f"{jt} did not cut body"
        if jt != "Tenon":
            full_face_cut = 8.89 * 60.96 * lumber_catalog.inches_to_cm(0.25)
            assert (v0 - target_b.volume) < 0.9 * full_face_cut, (
                f"{jt} cut entire face ({v0 - target_b.volume:.2f} cm3)"
            )
        verified_joints.append(jt)
    results.append({"test": "add_joinery_all_20_joints", "passed": True, "joints": verified_joints})

    # 6. Cut List & Kerf + Operation Log
    linear_raw, _ = kerf_command._collect_design_cuts(design)
    assert len(linear_raw) >= 1
    assert len(operation_log.SESSION_LOG.entries()) >= 5
    results.append({"test": "kerf_and_operation_log", "passed": True})

    return results


def run(_ctx=None):
    """Entry point for both fusion-cad-mcp `execute` and Fusion Scripts."""
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    try:
        design = adsk.fusion.Design.cast(app.activeProduct)
        results = _run_all_checks(design)
        payload = {"passed": True, "tests": results}
    except Exception:
        payload = {"passed": False, "error": traceback.format_exc()}
    finally:
        doc.close(False)

    print(json.dumps(payload, indent=2))
    return payload
