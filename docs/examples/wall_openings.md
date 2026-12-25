# Cut window openings with BRep modifiers

Model a wall and three window cutters as separate elements. Each cutter
drives a directed subtraction on the wall. Comparing the model and final
geometry shows the effect of those relationships.

![A wall with three rectangular through openings in COMPAS Desktop](../assets/examples/wall-openings/wall-openings.png)

Download the [script](../assets/examples/wall-openings/wall_openings.py)
and install the [Desktop extra](../installation.md#desktop-viewer). Run
`python wall_openings.py`, or add `--no-viewer` to print the wall volumes
headlessly. The example uses the COMPAS geometry API with COMPAS OCCT.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/wall-openings/wall_openings.py"
```
<!-- fmt:on -->

The original wall has a volume of 7.200 m³. Each cutter extends through the
wall thickness, and the final wall has a volume of 5.688 m³. Moving a cutter
updates the wall's final geometry. Enable **Window cutters** in the Scene
tree to inspect their extents.
