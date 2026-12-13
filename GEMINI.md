# TimberLine Workspace Rules

This is a Python Fusion 360 add-in (`joinery/`, `tests/`, `build_bundle.ps1`).

- Run `quality-coverage-gate` before finalizing code changes (`pytest` with `>=95%` per-module coverage, mocking Fusion 360 `adsk` runtime APIs in tests).
- Keep pure planning/geometry logic (`*_planner.py`, `joinery/`) separate from Fusion UI/command glue (`*_command.py`, `fusion_ui.py`).
