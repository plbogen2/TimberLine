"""Pure-math 2D sketch layout helpers for common woodworking joinery."""

from typing import List, Tuple

Rect2D = Tuple[float, float, float, float]  # (u0, v0, u1, v1)
Point2D = Tuple[float, float]


def compute_edge_strip_rect(
    face_bounds: Rect2D,
    edge_p0: Point2D,
    edge_p1: Point2D,
    width: float,
    offset: float = 0.0,
    overcut: float = 0.01,
    stop_inset: float = 0.0,
) -> Rect2D:
    """Compute a 2D cut rectangle parallel to a reference edge on a planar face.

    Used for Rabbet (offset=0), Half-Lap (offset=0, width=lap_length),
    Dado/Groove (offset>0), and Stopped Dado (stop_inset>0).
    """
    u_min, v_min, u_max, v_max = face_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])

    if du < dv:
        # Edge runs along V; cut steps inward along U.
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        if abs(u_edge - u_min) <= abs(u_edge - u_max):
            u0 = u_min + offset - (overcut if offset == 0.0 else 0.0)
            u1 = u_min + offset + width
        else:
            u0 = u_max - offset - width
            u1 = u_max - offset + (overcut if offset == 0.0 else 0.0)
        v0 = v_min + stop_inset if stop_inset > 0.0 else v_min - overcut
        v1 = v_max - stop_inset if stop_inset > 0.0 else v_max + overcut
        return (u0, v0, u1, v1)

    # Edge runs along U; cut steps inward along V.
    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    if abs(v_edge - v_min) <= abs(v_edge - v_max):
        v0 = v_min + offset - (overcut if offset == 0.0 else 0.0)
        v1 = v_min + offset + width
    else:
        v0 = v_max - offset - width
        v1 = v_max - offset + (overcut if offset == 0.0 else 0.0)
    u0 = u_min + stop_inset if stop_inset > 0.0 else u_min - overcut
    u1 = u_max - stop_inset if stop_inset > 0.0 else u_max + overcut
    return (u0, v0, u1, v1)


def compute_board_reference_params(
    face_bounds: Rect2D,
    edge_p0: Point2D,
    edge_p1: Point2D,
    ref_bounds: Rect2D,
) -> Tuple[float, float]:
    """Compute ``(offset, width)`` on a face from a mating board's 2D bounds.

    Measures perpendicular to ``edge_p0 -> edge_p1`` so selecting a mating
    board auto-fills the exact rabbet width, dado offset+width, or lap length.
    """
    u_min, v_min, u_max, v_max = face_bounds
    ru_min, rv_min, ru_max, rv_max = ref_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])

    if du < dv:
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        width = max(0.0, ru_max - ru_min)
        if abs(u_edge - u_min) <= abs(u_edge - u_max):
            offset = max(0.0, ru_min - u_min)
        else:
            offset = max(0.0, u_max - ru_max)
        return (offset, width)

    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    width = max(0.0, rv_max - rv_min)
    if abs(v_edge - v_min) <= abs(v_edge - v_max):
        offset = max(0.0, rv_min - v_min)
    else:
        offset = max(0.0, v_max - rv_max)
    return (offset, width)


def pick_best_reference_edge(
    face_bounds: Rect2D,
    edge_candidates: list,
    ref_bounds: Rect2D,
):
    """Pick the edge of ``face_bounds`` best aligned for cutting to ``ref_bounds``.

    ``edge_candidates`` is a list of ``(edge_obj, p0, p1)``. Prefers edges whose
    measured cut width fits strictly inside the face span perpendicular to the edge,
    breaking ties by smallest ``(offset, width)``.
    """
    u_min, v_min, u_max, v_max = face_bounds
    u_span = max(0.0, u_max - u_min)
    v_span = max(0.0, v_max - v_min)
    scored = []
    for edge_obj, p0, p1 in edge_candidates:
        offset, width = compute_board_reference_params(face_bounds, p0, p1, ref_bounds)
        du = abs(p0[0] - p1[0])
        dv = abs(p0[1] - p1[1])
        perp_span = u_span if du < dv else v_span
        fits = 1e-4 < width < perp_span - 1e-4
        scored.append((0 if fits else 1, offset, width, edge_obj))
    scored.sort(key=lambda item: (item[0], item[1], item[2]))
    _, best_off, best_w, best_edge = scored[0]
    return (best_edge, best_off, best_w)


def compute_centered_rect(
    face_bounds: Rect2D,
    short_dim: float,
    long_dim: float,
    offset_along: float = 0.0,
    offset_across: float = 0.0,
) -> Rect2D:
    """Compute a 2D rectangle aligned with the face's longer axis, with optional offsets."""
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    if face_u >= face_v:
        u_center = 0.5 * (u_min + u_max) + offset_along
        v_center = 0.5 * (v_min + v_max) + offset_across
        half_u = 0.5 * long_dim
        half_v = 0.5 * short_dim
    else:
        u_center = 0.5 * (u_min + u_max) + offset_across
        v_center = 0.5 * (v_min + v_max) + offset_along
        half_u = 0.5 * short_dim
        half_v = 0.5 * long_dim

    return (
        u_center - half_u,
        v_center - half_v,
        u_center + half_u,
        v_center + half_v,
    )


def compute_tongue_shoulder_rects(
    face_bounds: Rect2D,
    tongue_thick: float,
    overcut: float = 0.01,
) -> Tuple[Rect2D, Rect2D]:
    """Compute the two shoulder cut rectangles leaving a centered tongue."""
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    if face_u >= face_v:
        v_mid = 0.5 * (v_min + v_max)
        half_t = 0.5 * tongue_thick
        return (
            (u_min - overcut, v_min - overcut, u_max + overcut, v_mid - half_t),
            (u_min - overcut, v_mid + half_t, u_max + overcut, v_max + overcut),
        )
    u_mid = 0.5 * (u_min + u_max)
    half_t = 0.5 * tongue_thick
    return (
        (u_min - overcut, v_min - overcut, u_mid - half_t, v_max + overcut),
        (u_mid + half_t, v_min - overcut, u_max + overcut, v_max + overcut),
    )


def compute_centered_groove_rect(
    face_bounds: Rect2D,
    groove_thick: float,
    overcut: float = 0.01,
) -> Rect2D:
    """Compute a centered full-length groove rectangle along the face's longer axis."""
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    if face_u >= face_v:
        v_mid = 0.5 * (v_min + v_max)
        half_t = 0.5 * groove_thick
        return (u_min - overcut, v_mid - half_t, u_max + overcut, v_mid + half_t)
    u_mid = 0.5 * (u_min + u_max)
    half_t = 0.5 * groove_thick
    return (u_mid - half_t, v_min - overcut, u_mid + half_t, v_max + overcut)


def compute_finger_cut_rects(
    face_bounds: Rect2D,
    count: int = 0,
    cut_even: bool = True,
    overcut: float = 0.01,
    finger_width: float = 0.0,
) -> List[Rect2D]:
    """Fill fingers of ``finger_width`` (or ``count`` equal slices) across the longer axis."""
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    rects: List[Rect2D] = []

    if finger_width > 0.0:
        if face_u >= face_v:
            idx, cur = 0, u_min
            while cur < u_max - 1e-4:
                nxt = min(u_max, cur + finger_width)
                if (idx % 2 == 0) == cut_even:
                    x0 = cur - (overcut if idx == 0 else 0.0)
                    x1 = nxt + (overcut if nxt >= u_max - 1e-4 else 0.0)
                    rects.append((x0, v_min - overcut, x1, v_max + overcut))
                cur = nxt
                idx += 1
            return rects
        idx, cur = 0, v_min
        while cur < v_max - 1e-4:
            nxt = min(v_max, cur + finger_width)
            if (idx % 2 == 0) == cut_even:
                y0 = cur - (overcut if idx == 0 else 0.0)
                y1 = nxt + (overcut if nxt >= v_max - 1e-4 else 0.0)
                rects.append((u_min - overcut, y0, u_max + overcut, y1))
            cur = nxt
            idx += 1
        return rects

    if count <= 1:
        return []

    if face_u >= face_v:
        step = face_u / count
        for i in range(count):
            if (i % 2 == 0) == cut_even:
                x0 = u_min + i * step - (overcut if i == 0 else 0.0)
                x1 = u_min + (i + 1) * step + (overcut if i == count - 1 else 0.0)
                rects.append((x0, v_min - overcut, x1, v_max + overcut))
        return rects

    step = face_v / count
    for i in range(count):
        if (i % 2 == 0) == cut_even:
            y0 = v_min + i * step - (overcut if i == 0 else 0.0)
            y1 = v_min + (i + 1) * step + (overcut if i == count - 1 else 0.0)
            rects.append((u_min - overcut, y0, u_max + overcut, y1))
    return rects


def compute_dovetail_cut_polygons(
    face_bounds: Rect2D,
    count: int,
    depth: float,
    slope_ratio: float = 7.0,
    is_pins: bool = False,
    overcut: float = 0.01,
) -> List[List[Point2D]]:
    """Compute trapezoidal cut polygons for dovetail tails or pins along the long axis."""
    if count <= 0:
        return []
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    long_span = max(face_u, face_v)
    pitch = long_span / count
    flare = min(depth / slope_ratio, pitch * 0.2)
    polys: List[List[Point2D]] = []

    # Generate alternating trapezoidal waste pockets between tails/pins
    slots = count + 1 if not is_pins else count
    for i in range(slots):
        if not is_pins:
            # Cut pockets at outer ends and between tails
            c_left = -overcut if i == 0 else i * pitch - 0.25 * pitch
            c_right = long_span + overcut if i == count else i * pitch + 0.25 * pitch
            w_front_0 = max(-overcut, c_left - (0.0 if i == 0 else flare))
            w_front_1 = min(long_span + overcut, c_right + (0.0 if i == count else flare))
            w_back_0 = max(-overcut, c_left + (0.0 if i == 0 else flare))
            w_back_1 = min(long_span + overcut, c_right - (0.0 if i == count else flare))
        else:
            # Cut tail sockets between pins
            c_left = i * pitch + 0.25 * pitch
            c_right = i * pitch + 0.75 * pitch
            w_front_0 = c_left + flare
            w_front_1 = c_right - flare
            w_back_0 = c_left - flare
            w_back_1 = c_right + flare

        if face_u >= face_v:
            polys.append([
                (u_min + w_front_0, v_min - overcut),
                (u_min + w_front_1, v_min - overcut),
                (u_min + w_back_1, v_max + overcut),
                (u_min + w_back_0, v_max + overcut),
            ])
        else:
            polys.append([
                (u_min - overcut, v_min + w_front_0),
                (u_min - overcut, v_min + w_front_1),
                (u_max + overcut, v_min + w_back_1),
                (u_max + overcut, v_min + w_back_0),
            ])
    return polys


def compute_biscuit_slot_rects(
    face_bounds: Rect2D,
    count: int,
    edge_inset: float,
    slot_len: float,
    slot_thick: float,
) -> List[Rect2D]:
    """Compute centered rectangular biscuit slot profiles along the face's long axis."""
    centers = compute_dowel_centers(face_bounds, count, edge_inset)
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min
    rects: List[Rect2D] = []
    for cx, cy in centers:
        if face_u >= face_v:
            rects.append((
                cx - 0.5 * slot_len,
                cy - 0.5 * slot_thick,
                cx + 0.5 * slot_len,
                cy + 0.5 * slot_thick,
            ))
        else:
            rects.append((
                cx - 0.5 * slot_thick,
                cy - 0.5 * slot_len,
                cx + 0.5 * slot_thick,
                cy + 0.5 * slot_len,
            ))
    return rects


def compute_bowtie_polygon(
    face_bounds: Rect2D,
    width: float,
    length: float,
    waist_ratio: float = 0.55,
    offset_along: float = 0.0,
    offset_across: float = 0.0,
) -> List[Point2D]:
    """Compute a 6-point hourglass bowtie/butterfly key polygon with optional offsets."""
    u_min, v_min, u_max, v_max = face_bounds
    half_l = 0.5 * length
    half_w = 0.5 * width
    half_waist = half_w * waist_ratio

    if (u_max - u_min) >= (v_max - v_min):
        uc = 0.5 * (u_min + u_max) + offset_along
        vc = 0.5 * (v_min + v_max) + offset_across
        return [
            (uc - half_l, vc - half_w),
            (uc, vc - half_waist),
            (uc + half_l, vc - half_w),
            (uc + half_l, vc + half_w),
            (uc, vc + half_waist),
            (uc - half_l, vc + half_w),
        ]
    uc = 0.5 * (u_min + u_max) + offset_across
    vc = 0.5 * (v_min + v_max) + offset_along
    return [
        (uc - half_w, vc - half_l),
        (uc - half_waist, vc),
        (uc - half_w, vc + half_l),
        (uc + half_w, vc + half_l),
        (uc + half_waist, vc),
        (uc + half_w, vc - half_l),
    ]


def compute_birdsmouth_triangle(
    face_bounds: Rect2D,
    edge_p0: Point2D,
    edge_p1: Point2D,
    offset: float,
    seat_len: float,
    plumb_depth: float,
    overcut: float = 0.01,
) -> List[Point2D]:
    """Compute a 3-point triangular birdsmouth notch along a rafter edge."""
    u_min, v_min, u_max, v_max = face_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])

    if du < dv:
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        v_start = v_min + offset
        if abs(u_edge - u_min) <= abs(u_edge - u_max):
            return [
                (u_min - overcut, v_start),
                (u_min + plumb_depth, v_start),
                (u_min - overcut, v_start + seat_len),
            ]
        return [
            (u_max + overcut, v_start),
            (u_max - plumb_depth, v_start),
            (u_max + overcut, v_start + seat_len),
        ]

    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    u_start = u_min + offset
    if abs(v_edge - v_min) <= abs(v_edge - v_max):
        return [
            (u_start, v_min - overcut),
            (u_start, v_min + plumb_depth),
            (u_start + seat_len, v_min - overcut),
        ]
    return [
        (u_start, v_max + overcut),
        (u_start, v_max - plumb_depth),
        (u_start + seat_len, v_max + overcut),
    ]


def compute_dowel_centers(
    face_bounds: Rect2D,
    count: int,
    edge_inset: float,
    offset_along: float = 0.0,
    offset_across: float = 0.0,
) -> List[Point2D]:
    """Compute evenly spaced dowel hole centers along the face's longer axis."""
    if count <= 0:
        return []
    u_min, v_min, u_max, v_max = face_bounds
    face_u = u_max - u_min
    face_v = v_max - v_min

    if face_u >= face_v:
        u_center = 0.5 * (u_min + u_max) + offset_along
        v_center = 0.5 * (v_min + v_max) + offset_across
        if count == 1:
            return [(u_center, v_center)]
        start = u_min + edge_inset + offset_along
        end = u_max - edge_inset + offset_along
        if end <= start:
            start, end = u_min + offset_along, u_max + offset_along
        step = (end - start) / (count - 1)
        return [(start + i * step, v_center) for i in range(count)]

    u_center = 0.5 * (u_min + u_max) + offset_across
    v_center = 0.5 * (v_min + v_max) + offset_along
    if count == 1:
        return [(u_center, v_center)]
    start = v_min + edge_inset + offset_along
    end = v_max - edge_inset + offset_along
    if end <= start:
        start, end = v_min + offset_along, v_max + offset_along
    step = (end - start) / (count - 1)
    return [(u_center, start + i * step) for i in range(count)]


def compute_edge_line_centers(
    face_bounds: Rect2D,
    edge_p0: Point2D,
    edge_p1: Point2D,
    count: int,
    setback: float,
    end_inset: float,
) -> List[Point2D]:
    """Compute ``count`` evenly spaced centers inset ``setback`` from ``edge``."""
    if count <= 0:
        return []
    u_min, v_min, u_max, v_max = face_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])
    if du < dv:
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        u_pos = u_min + setback if abs(u_edge - u_min) <= abs(u_edge - u_max) else u_max - setback
        start, end = v_min + end_inset, v_max - end_inset
        if end <= start:
            start, end = v_min, v_max
        if count == 1:
            return [(u_pos, 0.5 * (start + end))]
        step = (end - start) / (count - 1)
        return [(u_pos, start + i * step) for i in range(count)]

    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    v_pos = v_min + setback if abs(v_edge - v_min) <= abs(v_edge - v_max) else v_max - setback
    start, end = u_min + end_inset, u_max - end_inset
    if end <= start:
        start, end = u_min, u_max
    if count == 1:
        return [(0.5 * (start + end), v_pos)]
    step = (end - start) / (count - 1)
    return [(start + i * step, v_pos) for i in range(count)]


def compute_pocket_hole_line_and_centers(
    face_bounds: Rect2D,
    edge_p0: Point2D,
    edge_p1: Point2D,
    setback: float,
    count: int,
    edge_inset: float,
) -> Tuple[Point2D, Point2D, Point2D, List[Point2D]]:
    """Compute setback line endpoints, inward-to-edge normal, and pocket centers.

    Returns ``(line_p0, line_p1, to_edge_dir_2d, centers)`` in sketch 2D space.
    """
    u_min, v_min, u_max, v_max = face_bounds
    du = abs(edge_p0[0] - edge_p1[0])
    dv = abs(edge_p0[1] - edge_p1[1])

    if du < dv:
        u_edge = 0.5 * (edge_p0[0] + edge_p1[0])
        if abs(u_edge - u_min) <= abs(u_edge - u_max):
            u_line = u_min + setback
            to_edge = (-1.0, 0.0)
        else:
            u_line = u_max - setback
            to_edge = (1.0, 0.0)

        if count <= 1:
            centers = [(u_line, 0.5 * (v_min + v_max))]
        else:
            v_start = v_min + edge_inset
            v_end = v_max - edge_inset
            if v_end <= v_start:
                v_start, v_end = v_min, v_max
            step = (v_end - v_start) / (count - 1)
            centers = [(u_line, v_start + i * step) for i in range(count)]
        return ((u_line, v_min), (u_line, v_max), to_edge, centers)

    v_edge = 0.5 * (edge_p0[1] + edge_p1[1])
    if abs(v_edge - v_min) <= abs(v_edge - v_max):
        v_line = v_min + setback
        to_edge = (0.0, -1.0)
    else:
        v_line = v_max - setback
        to_edge = (0.0, 1.0)

    if count <= 1:
        centers = [(0.5 * (u_min + u_max), v_line)]
    else:
        u_start = u_min + edge_inset
        u_end = u_max - edge_inset
        if u_end <= u_start:
            u_start, u_end = u_min, u_max
        step = (u_end - u_start) / (count - 1)
        centers = [(u_start + i * step, v_line) for i in range(count)]
    return ((u_min, v_line), (u_max, v_line), to_edge, centers)
