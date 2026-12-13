"""Pure-math 2D/3D layout planner for attaching a new board outward from a face."""

import math
from dataclasses import dataclass
from typing import Tuple

import lumber_catalog

ATTACH_JOINT_TYPES = (
    "Butt (Flush)",
    "Half-Lap",
    "Rabbet",
    "Dado / Groove",
    "Miter",
)

LENGTH_MODES = (
    "Exact Board Length",
    "Total Outer Span",
)

Rect2D = Tuple[float, float, float, float]  # (u0, v0, u1, v1)
Triangle2D = Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]


@dataclass(frozen=True)
class AttachPlan:
    """Geometry plan in the target face's sketch coordinates (cm).

    The selected face sits at ``z = 0``, with its outward normal along ``+Z``.
    The existing board lies behind the face (``z in [-existing_depth_cm, 0]``).
    """

    cross_section_rect: Rect2D
    start_z_cm: float
    extrude_z_cm: float
    existing_cut_depth_cm: float
    new_board_length_cm: float
    miter_axis_is_u: bool
    miter_existing_tri: Tuple[Triangle2D, ...]
    miter_new_tri: Tuple[Triangle2D, ...]
    miter_plane_coord: float
    miter_span_cm: float
    outer_angle_deg: float
    joint_type: str


def _compute_attach_frame(
    face_bounds: Rect2D,
    edge_p0: Tuple[float, float],
    edge_p1: Tuple[float, float],
    dim_along: float,
    dim_across: float,
    eff_offset: float,
    flip_along_edge: bool,
) -> dict:
    u_min, v_min, u_max, v_max = face_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])
    if du < dv:
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        is_left = abs(u_edge - u_min) <= abs(u_edge - u_max)
        if is_left:
            u0, u1 = u_min + eff_offset, u_min + eff_offset + dim_along
            edge_coord, inward_coord = u_min, u_min + dim_along
        else:
            u0, u1 = u_max - eff_offset - dim_along, u_max - eff_offset
            edge_coord, inward_coord = u_max, u_max - dim_along
        v0, v1 = (
            (v_max - dim_across, v_max) if flip_along_edge else (v_min, v_min + dim_across)
        )
        return {
            "rect": _norm_rect((u0, v0, u1, v1)),
            "edge_coord": edge_coord,
            "inward_coord": inward_coord,
            "miter_axis_is_u": True,
            "miter_plane_coord": v0,
            "miter_span": dim_across,
        }

    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    is_bottom = abs(v_edge - v_min) <= abs(v_edge - v_max)
    if is_bottom:
        v0, v1 = v_min + eff_offset, v_min + eff_offset + dim_along
        edge_coord, inward_coord = v_min, v_min + dim_along
    else:
        v0, v1 = v_max - eff_offset - dim_along, v_max - eff_offset
        edge_coord, inward_coord = v_max, v_max - dim_along
    u0, u1 = (
        (u_max - dim_across, u_max) if flip_along_edge else (u_min, u_min + dim_across)
    )
    return {
        "rect": _norm_rect((u0, v0, u1, v1)),
        "edge_coord": edge_coord,
        "inward_coord": inward_coord,
        "miter_axis_is_u": False,
        "miter_plane_coord": u0,
        "miter_span": dim_across,
    }


def _build_plan(
    frame: dict,
    start_z: float,
    extrude_z: float,
    cut_depth: float,
    new_len: float,
    outer_angle_deg: float,
    joint_type: str,
    ex_tris: Tuple = (),
    nw_tris: Tuple = (),
) -> AttachPlan:
    return AttachPlan(
        cross_section_rect=frame["rect"],
        start_z_cm=start_z,
        extrude_z_cm=extrude_z,
        existing_cut_depth_cm=cut_depth,
        new_board_length_cm=new_len,
        miter_axis_is_u=frame["miter_axis_is_u"],
        miter_existing_tri=ex_tris,
        miter_new_tri=nw_tris,
        miter_plane_coord=frame["miter_plane_coord"],
        miter_span_cm=frame["miter_span"],
        outer_angle_deg=outer_angle_deg,
        joint_type=joint_type,
    )


def _plan_butt(ctx: dict) -> AttachPlan:
    return _build_plan(
        ctx["frame"], 0.0, ctx["outward_len"], 0.0, ctx["outward_len"],
        ctx["outer_angle_deg"], ctx["joint_type"],
    )


def _plan_pocket(ctx: dict) -> AttachPlan:
    jd = ctx["joint_depth_cm"]
    ex_d = ctx["existing_depth_cm"]
    if jd > 0:
        cut_depth = jd
    elif ctx["joint_type"] == "Half-Lap" and ex_d > 0:
        cut_depth = ex_d / 2.0
    else:
        cut_depth = lumber_catalog.inches_to_cm(0.375)
    total_len = ctx["outward_len"] + cut_depth
    return _build_plan(
        ctx["frame"], -cut_depth, total_len, cut_depth, total_len,
        ctx["outer_angle_deg"], ctx["joint_type"],
    )


def _plan_miter(ctx: dict) -> AttachPlan:
    half_angle_rad = math.radians(ctx["outer_angle_deg"] / 2.0)
    cut_depth = ctx["dim_along"] * math.tan(half_angle_rad)
    if ctx["existing_depth_cm"] > 0:
        cut_depth = min(cut_depth, ctx["existing_depth_cm"])
    total_len = ctx["outward_len"] + cut_depth
    ec, ic = ctx["frame"]["edge_coord"], ctx["frame"]["inward_coord"]
    ex_tri = ((ec, 0.0), (ic, -cut_depth), (ic, 0.0))
    nw_tri = ((ec, 0.0), (ic, -cut_depth), (ec, -cut_depth))
    return _build_plan(
        ctx["frame"], -cut_depth, total_len, 0.0, total_len,
        ctx["outer_angle_deg"], ctx["joint_type"],
        ex_tris=(ex_tri,), nw_tris=(nw_tri,),
    )


_ATTACH_PLANNERS = {
    "Butt (Flush)": _plan_butt,
    "Half-Lap": _plan_pocket,
    "Rabbet": _plan_pocket,
    "Dado / Groove": _plan_pocket,
    "Miter": _plan_miter,
}


def compute_attach_plan(
    face_bounds: Rect2D,
    edge_p0: Tuple[float, float],
    edge_p1: Tuple[float, float],
    lumber: lumber_catalog.LumberSize,
    length_cm: float,
    existing_depth_cm: float,
    on_edge: bool = True,
    joint_type: str = "Butt (Flush)",
    length_mode: str = "Exact Board Length",
    flip_along_edge: bool = False,
    joint_depth_cm: float = 0.0,
    offset_cm: float = 0.0,
    outer_angle_deg: float = 90.0,
) -> AttachPlan:
    """Compute cross-section on ``face_bounds`` and outward extrusion along +Z."""
    if joint_type not in ATTACH_JOINT_TYPES:
        raise ValueError(f"Unsupported joint type: {joint_type}")
    if length_mode not in LENGTH_MODES:
        raise ValueError(f"Unsupported length mode: {length_mode}")
    if not (10.0 <= outer_angle_deg <= 170.0):
        raise ValueError("Outer angle must be between 10 and 170 degrees.")

    dim_along = lumber.thickness_cm if on_edge else lumber.width_cm
    dim_across = lumber.width_cm if on_edge else lumber.thickness_cm
    eff_offset = max(0.0, offset_cm) if joint_type == "Dado / Groove" else 0.0
    frame = _compute_attach_frame(
        face_bounds, edge_p0, edge_p1, dim_along, dim_across, eff_offset, flip_along_edge
    )
    outward_len = length_cm
    if length_mode == "Total Outer Span" and existing_depth_cm > 0:
        outward_len = max(0.1, length_cm - existing_depth_cm)

    ctx = {
        "frame": frame,
        "dim_along": dim_along,
        "outward_len": outward_len,
        "existing_depth_cm": existing_depth_cm,
        "joint_depth_cm": joint_depth_cm,
        "outer_angle_deg": outer_angle_deg,
        "joint_type": joint_type,
    }
    return _ATTACH_PLANNERS[joint_type](ctx)


def _norm_rect(r: Rect2D) -> Rect2D:
    x0, y0, x1, y1 = r
    return (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
