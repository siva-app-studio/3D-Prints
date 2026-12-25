# Structure

| Path | Role |
| --- | --- |
| `src/monitor_stand/model.py` | `StandParams`, the profile `layout`, `build_foot`, `build_fit_test`, and `stability`. All geometry lives here. |
| `src/monitor_stand/export.py` | Writes STL, STEP, and the preview into an output folder. |
| `src/monitor_stand/preview.py` | PNG with a side view and a shaded 3D view (matplotlib `Figure`, no pyplot). |
| `src/monitor_stand/cli.py` | The `monitor-stand` command. |
| `tests/test_model.py` | Geometry: validity, slot fit and tilt, stability, parameter validation. |
| `tests/test_export.py` | Files: watertight STL, STEP round trip, CLI. |
| `docs/preview.png` | README image of the default model. |
| `exports/` | Generated files. Ignored by git. |
