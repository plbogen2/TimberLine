# Changelog

All notable changes to **TimberLine** are documented in this file.

## [1.12.0] - 2026-12-13
### Added
- **Grain Lock & Shopping Summary (`Cut List & Kerf`):** Added **Lock Sheet Grain Direction** checkbox (`allow_rotation=False`) and a **Shopping Summary** with total boards, linear feet, board feet, and sheet count.
- **Stopped (Blind) Dado:** Added `Stopped Dado (Blind)` with configurable **Stop Inset (Ends)** and **Fit Clearance**.
- **Cabinetry Drilling Presets:** Added `Shelf Pin Holes` and `35mm Hinge Cup` (`22 mm` setback, `35 mm` bore, `12 mm` depth) in **Add Joinery**.
- **Furniture Shaping & Edge Profiles:** Added `Leg Taper`, `Edge Chamfer`, and `Edge Roundover` in **Add Joinery**.

## [1.11.0] - 2026-12-13
### Added
- **Face-Joint Offsets & Mortise Auto-Position:** Added **Offset Along Face** and **Offset Across Face** inputs for `Tenon`, `Mortise`, `Bowtie / Butterfly Key`, and `Dowel Holes`; picking a **Reference Board** for `Mortise` now auto-positions the pocket where the mating board meets the face.
- **Fit Clearance:** Added a **Fit Clearance** input (`0 in` default) on female socket/slot joints (`Rabbet`, `Dado / Groove`, `Sliding Dovetail`, `Mortise`, `Box Joint`) to add glue/router/CNC clearance.
- **Convert Corner Dado / Housing:** Added **Dado / Housing (A=Dado, B=Full)** and **Dado / Housing (B=Dado, A=Full)** to **Convert Corner**.

## [1.10.4] - 2026-12-13
### Refactored
- **Final Zero-Debt Pass:** Replaced the last silent `except Exception: pass` in `attach_command.py`, flattened `LumberInputChangedHandler` into a `_LUMBER_CHANGE_HANDLERS` dispatch table and adopted `fusion_ui` factory helpers in `TimberLine.py`, and split `execute_sliding_dovetail` into `_resolve_dovetail_axis` and `_draw_dovetail_profiles`.

## [1.10.3] - 2026-12-13
### Refactored
- **Design Pattern Refactors:** Added `_ATTACH_PLANNERS` strategy table in `attach_planner.py`, shared `add_dropdown` / `add_selection` / `wire_handlers` factory helpers in `fusion_ui.py` across command dialogs, and split `_execute_attach` in `attach_command.py` into `_read_attach_inputs`, `_resolve_target_component`, `_build_attached_body`, and `_apply_attach_cuts`.

## [1.10.2] - 2026-12-13
### Refactored
- **Code Quality & Cleanup:** Extracted `joinery_ref.py` from `joinery_command.py`, deduplicated `face_bounds_2d` and `measure_body_depth_into_face` into `joinery/base.py`, refactored `compute_corner_cuts` into a strategy dispatch map, hid temporary construction sketches in `sliding_dovetail.py` and `scarf.py`, and replaced silent `except Exception: pass` blocks with `fusion_ui.log_exception`.

## [1.10.1] - 2026-12-13
### Improved
- **Finger-Width Box Joints:** Replaced fixed 3/5-finger presets in **Convert Corner** with a single **Box Joint** option and a **Finger Width** input (`0.5 in` default) that tiles across the full board width; updated **Box Joint (Even/Odd Slots)** in **Add Joinery** to use **Finger Width** (`0.5 in`) as well.

## [1.10.0] - 2026-12-13
### Added
- **Expanded Convert Corner Joinery:** Added **Bridle (A=Tenon, B=Slot)**, **Mortise & Tenon** (both directions), **Rabbet** (both directions), and **Box Joint (3-Finger & 5-Finger)** to **Convert Corner** (`corner_planner.py`, `corner_command.py`).

## [1.9.10] - 2026-12-13
### Fixed
- **Sliding Dovetail Positive (Male) Mode:** Instead of extruding material onto the board, `Dovetail (Positive / Cut Sides)` now cuts both shoulders down to `-depth` (narrower `Neck Width` at the root, wider `Neck Width + 2*flare` at the face), carving the male sliding dovetail out of the board itself.

## [1.9.9] - 2026-12-13
### Improved
- **Sliding Dovetail Redesign:** `Sliding Dovetail` now only requires selecting a **Target Face** and lets you choose **Direction** (`Along Face (Long)` / `Across Face (Short)`), **Profile Type** (`Slot (Negative / Cut)` / `Dovetail (Positive / Add)`), **Offset from Center** (default `0 in`), **Neck Width**, **Depth / Height**, and **Dovetail Angle** (`deg`).

## [1.9.8] - 2026-12-13
### Improved
- **Sliding Dovetail Reference Board Support:** Added **Sliding Dovetail** to `_BOARD_REF_JOINTS` so picking a **Reference Board** auto-fills the matching edge, **Offset from Edge**, **Neck Width**, and **Depth**.

## [1.9.7] - 2026-12-13
### Improved
- **Add Joinery UI Polish:** Fixed parameter labels (`Finger Count`, `Tail Count`, `Pin Count`, `Slot Count`, `End Inset`, `Pilot Dia`), added `#20 / #10 / #0` **Biscuit Size** presets for `Biscuit Slot`, and added **Reference Board** auto-sizing for `Mortise` and `Bridle (Open Mortise)`.

## [1.9.6] - 2026-12-13
### Fixed
- **Add Joinery Dialog & Live Preview:** Eliminated timeline sketch creation/deletion inside `InputChangedEventHandler` using pure-math plane projection (`_compute_ref_params_on_face`), ordered **Reference Board** before **Reference Edge**, handled foreign-board edge clicks gracefully, enlarged the dialog (`420×500`) with a 3-row **How to Use** box, and surfaced any preview error directly in **How to Use**.

## [1.9.5] - 2026-12-13
### Fixed
- **Add-In Hot Reload:** Reload all TimberLine submodules inside `run(context)` so stopping and re-running TimberLine in Fusion's Add-Ins dialog immediately picks up updated code without restarting Fusion.

## [1.9.4] - 2026-12-13
### Improved
- **Add Joinery UX:** Selecting a **Reference Board** now auto-fills **Depth** (thickness of the mating board) as well as **Width**/**Offset**, and automatically picks the best matching **Reference Edge** if none is selected.
- **Add Joinery Live Preview & Guidance:** Added a live viewport preview (`executePreview`) and a dynamic **How to Use** prompt inside the **Add Joinery** dialog.

## [1.9.3] - 2026-12-13
### Fixed
- **Face-Sketch Profile Filtering:** Added `collect_profiles_in_rects` so sketches created on a `BRepFace` never extrude the projected outer face boundary or outside overcut slivers, and batched multi-slot cuts (`Box Joint`, `Biscuit Slot`, `Tongue`) into a single sketch so `face` is never invalidated mid-loop.

## [1.9.2] - 2026-12-01
### Added
- **In-Fusion E2E Test Runner** (`tests/e2e_fusion_mcp.py`) runnable via `fusion-cad-mcp` `execute` or Fusion Scripts, verifying real geometry creation and volume/dimension assertions across **Create Lumber**, **Attach Board**, **Convert Corner**, **Fill Panel**, **Add Joinery** (all 20 joint types), and **Cut List & Kerf**.

## [1.9.1] - 2026-11-24
### Fixed
- **Attach Board:** Create `start_plane`, the new board body, and miter cuts **before** cutting `face` so cutting `face` never invalidates its `BRepFace` reference during `Half-Lap`, `Rabbet`, `Dado`, or `Miter`.
- **Convert Corner:** Support **touching (butt-jointed) boards** in addition to overlapping boards by automatically extending the butted board across the corner junction before cutting `Half-Lap`, `Miter`, or `Bridle`.

## [1.9.0] - 2026-11-22
### Added
- **N-Board Polygonal Fill Panel:** **Fill Panel** now accepts 2 or more boards (unlimited max) and generates N-sided polygonal panels (e.g., **6-sided hexagonal**, **8-sided octagonal**) with automatic dados/rabbets into every surrounding board.
- **Arbitrary Outer Angle for All Attach Joints:** **Outer Angle** (`10°–170°`) is now available for **Butt**, **Half-Lap**, **Rabbet**, **Dado**, and **Miter** in **Attach Board**.

## [1.8.0] - 2026-11-22
### Added
- **Fill Panel** command (`TimberLine → Fill Panel`) to fill an opening between 2 to 4 boards with a sheet panel and automatically cut matching dados or rabbets into the surrounding boards.

## [1.7.0] - 2026-11-22
### Added
- **Convert Corner** command (`TimberLine → Convert Corner`) to convert any two overlapping boards at a corner into a **Half-Lap**, **Miter (45°)**, **Bridle (A=Slot, B=Tenon)**, or trimmed **Butt** joint.

## [1.6.0] - 2026-11-22
### Added
- **Scarf Joint** (`joinery/scarf.py`)
- **Birdsmouth Notch** (`joinery/birdsmouth.py`)
- **Bowtie / Butterfly Key** (`joinery/bowtie.py`)
- **Sliding Dovetail** (`joinery/sliding_dovetail.py`)

## [1.5.0] - 2026-11-22
### Added
- **Bridle (Open Mortise)** (`joinery/bridle.py`)
- **Tongue (Edge)** & **Groove / Spline** (`joinery/tongue_groove.py`)
- **Box Joint (Even Slots)** & **Box Joint (Odd Slots)** (`joinery/box_joint.py`)
- **Dovetail (Tails)** & **Dovetail (Pins)** (`joinery/dovetail.py`)
- **Biscuit Slot** (`joinery/biscuit.py`)

## [1.4.1] - 2026-11-22
### Changed
- Extracted each joinery technique into its own module under `joinery/` (`edge_cuts.py`, `housing_2board.py`, `mortise_tenon.py`, `pocket_holes.py`, `dowel_holes.py`, `base.py`) with a registry in `joinery/__init__.py`.

## [1.4.0] - 2026-11-22
### Added
- **Rabbet** and **Dado / Groove** corner joints in **Attach Board** (with configurable **Joint Depth** and **Offset from Edge**).
- Configurable **Outer Angle** (e.g., `90 deg`, `120 deg`, `60 deg`) for **Miter** joints in **Attach Board**.

### Fixed
- **Half-Lap** in **Attach Board** now uses an explicit **Lap Depth** (default `0.75 in`) instead of deriving half of the full board length on end faces.

## [1.3.4] - 2026-11-22
### Fixed
- Automatically remove any legacy promoted TimberLine buttons from `SolidCreatePanel` so commands appear only in the dedicated **TimberLine** section.

## [1.3.3] - 2026-11-22
### Changed
- Placed all 5 TimberLine commands (**Create Lumber**, **Attach Board**, **Add Joinery**, **Cut List & Kerf**, **List Operations**) into their own dedicated **TimberLine** toolbar panel on the **Solid** tab.

## [1.3.2] - 2026-11-22
### Fixed
- **Attach Board** now extrudes the new board **outward** from the selected **Source Face** (`+Z` normal) instead of sideways off the face, with **Half-Lap** and **Miter (45°)** overlapping into the existing board behind the face.

## [1.3.1] - 2026-11-22
### Changed
- **Create Lumber** and **Attach Board** now default **Create New Component** to `False`, creating each board as a named `BRepBody` directly in the active component.

## [1.3.0] - 2026-11-22
### Added
- **Attach Board** command (`Solid → Create → Attach Board`) for iterative board → joint → next-board building with **Butt (Flush)** (exact length or total outer span), **Miter (45°)**, and **Half-Lap** corner joints.
- **List Operations** command (`Solid → Create → List Operations`) displaying session TimberLine operations and Fusion's design timeline with `.txt` export.

### Removed
- Replaced rigid 4-sided **Create Frame** preset with the flexible **Attach Board** workflow.

## [1.2.0] - 2026-11-22
### Added
- **Create Frame** command (`Solid → Create → Create Frame`) to build assembled 4-sided rectangular frames (e.g., `8' × 4'` table/workbench aprons) with automatic rail length adjustments for **Butt (Long Rails Full)**, **Butt (Short Rails Full)**, **Mitered (45°)**, and **Half-Lap Corners**.

## [1.1.0] - 2026-11-22
### Added
- **Sheet Stock** support (Plywood, MDF, Hardboard, Baltic Birch) with per-material max-sheet validation and presets.
- **Add Joinery** command: Rabbet, Dado / Groove, Half-Lap, Tenon, Mortise, 15° Pocket Holes, Dowel Holes, **Reference Board** auto-sizing, and **Housing / Dado (2-Board)** boolean cut.
- **Cut List & Kerf** planner with 1D/2D blade-kerf packing and `.txt` export.
- **Autodesk App Store** `.bundle` packaging (`PackageContents.xml`, `build_bundle.ps1`).
- Automated `tests/` suite with >=95% per-module statement coverage.

### Fixed
- `TimberLine.manifest` schema (`autodeskProduct: "Fusion360"`, `type: "addin"`).
- Single-component **Part Design** fallback when `addNewComponent` is restricted.
- 15° pocket hole drill angle (`75°` perpendicular plane) and outward start-plane offset.

## [1.0.0] - 2026-11-22
### Added
- Initial release with **Create Lumber** for North American nominal dimensional lumber (`1x`, `2x`, `4x`, `6x`, `5/4` decking).
