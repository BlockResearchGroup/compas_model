# Cut a plan through a small building

Place columns, beams, slabs, and infill walls on a labelled three-dimensional
grid. Then cut a horizontal plan through the upper storey to see which
elements cross that level.

![Two-storey building in COMPAS Desktop with columns, beams, floor slabs, and infill walls beneath an outlined roof](../assets/examples/small-building/small-building.png)

Download the [script](../assets/examples/small-building/small_building.py),
install [COMPAS Grid](../installation.md#grid-placements) and the
[Desktop extra](../installation.md#desktop-viewer), and run
`python small_building.py`. Add `--no-viewer` to print the section areas without
opening Desktop.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/small-building/small_building.py"
```
<!-- fmt:on -->

Both storeys use the same grid, with named axes in plan and separate marks
for the two floors and roof. Columns use vertical spans. Beams and walls
use horizontal spans. Slabs use centered face placements. The instances on
both storeys share the same definitions, with offsets where members sit
away from a grid line or level. The cut at 4.2 m crosses four columns and
two infill walls.
Hide **Elements** in the **Scene** tree to inspect the layout in **Grids**.
Use the selector above the **Scene** tree to open **Upper-storey plan** and
choose **Top** view.
