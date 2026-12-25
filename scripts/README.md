# Development scripts

These scripts exercise edge cases, run numerical assertions, and optionally
open the standard Desktop Viewer for visual checks. User-facing snippets live
in [the documentation](../docs/examples/index.md).

Run from the repository root.

```bash
uv run python scripts/sectioning/mesh_sections_and_clips.py --no-viewer
uv run --extra viz python scripts/contact_detection/cross_vault_model_viewer.py
```

For development against the shared scene insertion changes in local COMPAS
and Desktop checkouts, run with both source directories on `PYTHONPATH`.

```bash
PYTHONPATH=../compas/src:../compas_desktop/src uv run --no-sync pytest tests/test_desktop_model_viewer.py
```
