"""Pure-math 3D overlap planner for converting an existing 2-board corner into a joint."""

from dataclasses import dataclass
from typing import List, Optional, Tuple

CORNER_CONVERT_TYPES = (
    "Half-Lap",
    "Miter (45°)",
    "Bridle (A=Slot, B=Tenon)",
    "Bridle (A=Tenon, B=Slot)",
    "Mortise & Tenon (A=Mortise, B=Tenon)",
    "Mortise & Tenon (A=Tenon, B=Mortise)",
    "Rabbet (A=Rabbet, B=Full)",
    "Rabbet (B=Rabbet, A=Full)",
    "Dado / Housing (A=Dado, B=Full)",
    "Dado / Housing (B=Dado, A=Full)",
    "Box Joint",
    "Butt (Trim A to B)",
    "Butt (Trim B to A)",
)

AXIS_CHOICES = ("Auto (Thinnest)", "X", "Y", "Z")

Box3D = Tuple[float, float, float, float, float, float]  # (x0, y0, z0, x1, y1, z1)
Point2D = Tuple[float, float]


@dataclass(frozen=True)
class MiterPrismSpec:
    """Triangular prism cut in the (u_axis, v_axis) plane extruded along extrude_axis."""

    u_axis: int  # 0=X, 1=Y, 2=Z
    v_axis: int
    extrude_axis: int
    tri_2d: Tuple[Point2D, Point2D, Point2D]
    ext_min: float
    ext_max: float


@dataclass(frozen=True)
class CornerCutPlan:
    joint_type: str
    a_boxes: Tuple[Box3D, ...]
    b_boxes: Tuple[Box3D, ...]
    a_miter: Optional[MiterPrismSpec] = None
    b_miter: Optional[MiterPrismSpec] = None
    extend_a_box: Optional[Box3D] = None
    extend_b_box: Optional[Box3D] = None
    use_boolean_trim_a: bool = False
    use_boolean_trim_b: bool = False


def compute_overlap_box(box_a: Box3D, box_b: Box3D, eps: float = 1e-4) -> Optional[Box3D]:
    """Return the 3D intersection box of ``box_a`` and ``box_b``, or ``None``."""
    x0 = max(box_a[0], box_b[0])
    y0 = max(box_a[1], box_b[1])
    z0 = max(box_a[2], box_b[2])
    x1 = min(box_a[3], box_b[3])
    y1 = min(box_a[4], box_b[4])
    z1 = min(box_a[5], box_b[5])
    if x1 - x0 <= eps or y1 - y0 <= eps or z1 - z0 <= eps:
        return None
    return (x0, y0, z0, x1, y1, z1)


def compute_corner_junction(
    box_a: Box3D, box_b: Box3D, touch_eps: float = 0.05
) -> Tuple[Optional[Box3D], Optional[Box3D], Optional[Box3D]]:
    """Return ``(junction_box, extend_a_box, extend_b_box)`` for overlapping or touching boards."""
    overlap = compute_overlap_box(box_a, box_b)
    if overlap is not None:
        return (overlap, None, None)

    for ax in (0, 1, 2):
        other = [i for i in (0, 1, 2) if i != ax]
        o0_lo = max(box_a[other[0]], box_b[other[0]])
        o0_hi = min(box_a[other[0] + 3], box_b[other[0] + 3])
        o1_lo = max(box_a[other[1]], box_b[other[1]])
        o1_hi = min(box_a[other[1] + 3], box_b[other[1] + 3])
        if o0_hi - o0_lo <= 1e-4 or o1_hi - o1_lo <= 1e-4:
            continue

        # Check if A ends where B starts, or B ends where A starts
        if abs(box_a[ax + 3] - box_b[ax]) <= touch_eps or abs(box_b[ax + 3] - box_a[ax]) <= touch_eps:
            span_a = box_a[ax + 3] - box_a[ax]
            span_b = box_b[ax + 3] - box_b[ax]
            if span_a <= span_b:
                # B butts into A's side; extend B across A
                vals = [0.0] * 6
                vals[other[0]], vals[other[0] + 3] = o0_lo, o0_hi
                vals[other[1]], vals[other[1] + 3] = o1_lo, o1_hi
                vals[ax], vals[ax + 3] = box_a[ax], box_a[ax + 3]
                junc: Box3D = (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])
                return (junc, None, junc)
            vals = [0.0] * 6
            vals[other[0]], vals[other[0] + 3] = o0_lo, o0_hi
            vals[other[1]], vals[other[1] + 3] = o1_lo, o1_hi
            vals[ax], vals[ax + 3] = box_b[ax], box_b[ax + 3]
            junc = (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])
            return (junc, junc, None)

    return (None, None, None)


def _pick_split_axis(overlap: Box3D, axis_choice: str) -> int:
    if axis_choice == "X":
        return 0
    if axis_choice == "Y":
        return 1
    if axis_choice == "Z":
        return 2
    spans = (overlap[3] - overlap[0], overlap[4] - overlap[1], overlap[5] - overlap[2])
    return min(range(3), key=lambda i: spans[i])


def _replace_axis(box: Box3D, axis: int, lo: float, hi: float) -> Box3D:
    vals = list(box)
    vals[axis] = lo
    vals[axis + 3] = hi
    return (vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])


def _plan_half_lap(ctx: dict) -> CornerCutPlan:
    ov, ax = ctx["overlap"], ctx["axis"]
    lo, hi = ov[ax], ov[ax + 3]
    mid = 0.5 * (lo + hi)
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=(_replace_axis(ov, ax, mid, hi),),
        b_boxes=(_replace_axis(ov, ax, lo, mid),),
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


def _plan_bridle(ctx: dict) -> CornerCutPlan:
    ov, ax = ctx["overlap"], ctx["axis"]
    lo, hi = ov[ax], ov[ax + 3]
    span = hi - lo
    t1, t2 = lo + span / 3.0, lo + 2.0 * span / 3.0
    slot_boxes = (_replace_axis(ov, ax, t1, t2),)
    tenon_boxes = (_replace_axis(ov, ax, lo, t1), _replace_axis(ov, ax, t2, hi))
    a_is_slot = ctx["joint_type"] == "Bridle (A=Slot, B=Tenon)"
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=slot_boxes if a_is_slot else tenon_boxes,
        b_boxes=tenon_boxes if a_is_slot else slot_boxes,
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


def _plan_mortise_tenon(ctx: dict) -> CornerCutPlan:
    ov, ax = ctx["overlap"], ctx["axis"]
    lo, hi = ov[ax], ov[ax + 3]
    span = hi - lo
    t1, t2 = lo + span / 3.0, lo + 2.0 * span / 3.0
    other = [i for i in (0, 1, 2) if i != ax]
    w_ax = max(other, key=lambda i: ov[i + 3] - ov[i])
    w_lo, w_hi = ov[w_ax], ov[w_ax + 3]
    w_q1 = w_lo + 0.25 * (w_hi - w_lo)
    w_q3 = w_lo + 0.75 * (w_hi - w_lo)
    mid_strip = _replace_axis(ov, ax, t1, t2)
    mortise_box = _replace_axis(mid_strip, w_ax, w_q1, w_q3)
    tenon_cuts = (
        _replace_axis(ov, ax, lo, t1),
        _replace_axis(ov, ax, t2, hi),
        _replace_axis(mid_strip, w_ax, w_lo, w_q1),
        _replace_axis(mid_strip, w_ax, w_q3, w_hi),
    )
    a_is_mortise = ctx["joint_type"] == "Mortise & Tenon (A=Mortise, B=Tenon)"
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=(mortise_box,) if a_is_mortise else tenon_cuts,
        b_boxes=tenon_cuts if a_is_mortise else (mortise_box,),
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


def _plan_rabbet(ctx: dict) -> CornerCutPlan:
    ov = ctx["overlap"]
    a_is_rabbet = ctx["joint_type"] in (
        "Rabbet (A=Rabbet, B=Full)",
        "Dado / Housing (A=Dado, B=Full)",
    )
    full_box = ctx["box_b"] if a_is_rabbet else ctx["box_a"]
    rab_ax = max(
        range(3),
        key=lambda i: (full_box[i + 3] - full_box[i]) - (ov[i + 3] - ov[i]),
    )
    r_lo, r_hi = ov[rab_ax], ov[rab_ax + 3]
    r_mid = 0.5 * (r_lo + r_hi)
    full_center = 0.5 * (full_box[rab_ax] + full_box[rab_ax + 3])
    if full_center <= r_mid:
        inner_box = _replace_axis(ov, rab_ax, r_lo, r_mid)
        outer_box = _replace_axis(ov, rab_ax, r_mid, r_hi)
    else:
        inner_box = _replace_axis(ov, rab_ax, r_mid, r_hi)
        outer_box = _replace_axis(ov, rab_ax, r_lo, r_mid)
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=(inner_box,) if a_is_rabbet else (outer_box,),
        b_boxes=(outer_box,) if a_is_rabbet else (inner_box,),
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


def _plan_box_joint(ctx: dict) -> CornerCutPlan:
    ov = ctx["overlap"]
    f_ax = max(range(3), key=lambda i: ov[i + 3] - ov[i])
    f_lo, f_hi = ov[f_ax], ov[f_ax + 3]
    step = max(0.1, ctx["finger_width_cm"])
    a_cuts, b_cuts = [], []
    idx, cursor = 0, f_lo
    while cursor < f_hi - 1e-4:
        nxt = min(f_hi, cursor + step)
        sl = _replace_axis(ov, f_ax, cursor, nxt)
        (a_cuts if idx % 2 == 0 else b_cuts).append(sl)
        cursor = nxt
        idx += 1
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=tuple(a_cuts),
        b_boxes=tuple(b_cuts),
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


def _plan_miter(ctx: dict) -> CornerCutPlan:
    ov, ax = ctx["overlap"], ctx["axis"]
    lo, hi = ov[ax], ov[ax + 3]
    other = [i for i in (0, 1, 2) if i != ax]
    u_ax, v_ax = other[0], other[1]
    u0, u1 = ov[u_ax], ov[u_ax + 3]
    v0, v1 = ov[v_ax], ov[v_ax + 3]
    a_u_center = 0.5 * (ctx["box_a"][u_ax] + ctx["box_a"][u_ax + 3])
    b_v_center = 0.5 * (ctx["box_b"][v_ax] + ctx["box_b"][v_ax + 3])
    u_outer = u1 if a_u_center <= 0.5 * (u0 + u1) else u0
    u_inner = u0 if u_outer == u1 else u1
    v_outer = v1 if b_v_center <= 0.5 * (v0 + v1) else v0
    v_inner = v0 if v_outer == v1 else v1
    tri_a = ((u_outer, v_outer), (u_inner, v_inner), (u_outer, v_inner))
    tri_b = ((u_outer, v_outer), (u_inner, v_inner), (u_inner, v_outer))
    return CornerCutPlan(
        joint_type=ctx["joint_type"],
        a_boxes=(),
        b_boxes=(),
        a_miter=MiterPrismSpec(u_ax, v_ax, ax, tri_a, lo, hi),
        b_miter=MiterPrismSpec(u_ax, v_ax, ax, tri_b, lo, hi),
        extend_a_box=ctx["ext_a"],
        extend_b_box=ctx["ext_b"],
    )


_CORNER_PLANNERS = {
    "Half-Lap": _plan_half_lap,
    "Miter (45°)": _plan_miter,
    "Bridle (A=Slot, B=Tenon)": _plan_bridle,
    "Bridle (A=Tenon, B=Slot)": _plan_bridle,
    "Mortise & Tenon (A=Mortise, B=Tenon)": _plan_mortise_tenon,
    "Mortise & Tenon (A=Tenon, B=Mortise)": _plan_mortise_tenon,
    "Rabbet (A=Rabbet, B=Full)": _plan_rabbet,
    "Rabbet (B=Rabbet, A=Full)": _plan_rabbet,
    "Dado / Housing (A=Dado, B=Full)": _plan_rabbet,
    "Dado / Housing (B=Dado, A=Full)": _plan_rabbet,
    "Box Joint": _plan_box_joint,
}


def compute_corner_cuts(
    box_a: Box3D,
    box_b: Box3D,
    joint_type: str = "Half-Lap",
    axis_choice: str = "Auto (Thinnest)",
    finger_width_cm: float = 1.27,
) -> CornerCutPlan:
    """Compute the exact 3D cuts on Board A and Board B to convert their corner."""
    if joint_type not in CORNER_CONVERT_TYPES:
        raise ValueError(f"Unsupported corner joint type: {joint_type}")
    if joint_type == "Butt (Trim A to B)":
        return CornerCutPlan(joint_type, (), (), use_boolean_trim_a=True)
    if joint_type == "Butt (Trim B to A)":
        return CornerCutPlan(joint_type, (), (), use_boolean_trim_b=True)

    overlap, ext_a, ext_b = compute_corner_junction(box_a, box_b)
    if overlap is None:
        raise ValueError("Boards must overlap or touch at the corner to convert.")

    ctx = {
        "joint_type": joint_type,
        "box_a": box_a,
        "box_b": box_b,
        "overlap": overlap,
        "ext_a": ext_a,
        "ext_b": ext_b,
        "axis": _pick_split_axis(overlap, axis_choice),
        "finger_width_cm": finger_width_cm,
    }
    return _CORNER_PLANNERS[joint_type](ctx)
