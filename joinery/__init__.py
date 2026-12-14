"""Registry of TimberLine joinery technique modules."""

from typing import Callable, Dict

from joinery import (
    birdsmouth,
    biscuit,
    bowtie,
    box_joint,
    bridle,
    cabinet_holes,
    dovetail,
    dowel_holes,
    edge_cuts,
    edge_profile,
    housing_2board,
    mortise_tenon,
    pocket_holes,
    scarf,
    sliding_dovetail,
    tongue_groove,
)

FACE_JOINTS: Dict[str, Callable] = {
    "Tenon": mortise_tenon.execute_tenon,
    "Mortise": mortise_tenon.execute_mortise,
    "Bridle (Open Mortise)": bridle.execute_bridle_slot,
    "Tongue (Edge)": tongue_groove.execute_tongue,
    "Groove / Spline": tongue_groove.execute_groove,
    "Box Joint (Even Slots)": lambda c, f, i: box_joint.execute_box_joint(c, f, i, cut_even=True),
    "Box Joint (Odd Slots)": lambda c, f, i: box_joint.execute_box_joint(c, f, i, cut_even=False),
    "Dovetail (Tails)": lambda c, f, i: dovetail.execute_dovetail(c, f, i, is_pins=False),
    "Dovetail (Pins)": lambda c, f, i: dovetail.execute_dovetail(c, f, i, is_pins=True),
    "Bowtie / Butterfly Key": bowtie.execute_bowtie,
    "Biscuit Slot": biscuit.execute_biscuit_slots,
    "Dowel Holes": dowel_holes.execute_dowel_holes,
    "Sliding Dovetail": sliding_dovetail.execute_sliding_dovetail,
}

EDGE_JOINTS: Dict[str, Callable] = {
    "Rabbet": lambda c, f, e, i: edge_cuts.execute_edge_joint("Rabbet", c, f, e, i),
    "Dado / Groove": lambda c, f, e, i: edge_cuts.execute_edge_joint("Dado / Groove", c, f, e, i),
    "Stopped Dado (Blind)": lambda c, f, e, i: edge_cuts.execute_edge_joint(
        "Stopped Dado (Blind)", c, f, e, i
    ),
    "Half-Lap": lambda c, f, e, i: edge_cuts.execute_edge_joint("Half-Lap", c, f, e, i),
    "Scarf Joint": scarf.execute_scarf,
    "Birdsmouth Notch": birdsmouth.execute_birdsmouth,
    "Pocket Holes (15°)": pocket_holes.execute_pocket_holes,
    "Shelf Pin Holes": lambda c, f, e, i: cabinet_holes.execute_edge_bore_row(
        c, f, e, i, "Shelf Pin Holes"
    ),
    "35mm Hinge Cup": lambda c, f, e, i: cabinet_holes.execute_edge_bore_row(
        c, f, e, i, "35mm Hinge Cup"
    ),
    "Leg Taper": edge_profile.execute_leg_taper,
    "Edge Chamfer": edge_profile.execute_edge_chamfer,
    "Edge Roundover": edge_profile.execute_edge_roundover,
}

TWO_BOARD_JOINTS: Dict[str, Callable] = {
    "Housing / Dado (2-Board)": housing_2board.execute_two_board_housing,
}
