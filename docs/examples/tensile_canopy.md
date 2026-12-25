# Form-find a tensile shade canopy

Use the force density method to find the prestressed shape of a shade canopy
with four fixed membrane corners. Use the resulting corner reactions to lay
out the supporting poles, corner ties, and guy ties.

![Tensile shade canopy in COMPAS Desktop with a curved turquoise membrane, four poles, and orange ties to the membrane corners and ground anchors](../assets/examples/tensile-canopy/tensile-canopy.png)

With the [standard installation](../installation.md#standard-installation),
add a COMPAS 3-compatible release of the solver with
`python -m pip install compas_fd`. Download the
[script](../assets/examples/tensile-canopy/tensile_canopy.py) and run
`python tensile_canopy.py --no-viewer` to print the equilibrium residual,
membrane area, tie lengths, and support forces. To inspect the solved shape
in Desktop, install the [Desktop extra](../installation.md#desktop-viewer)
and run `python tensile_canopy.py`.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/tensile-canopy/tensile_canopy.py"
```
<!-- fmt:on -->

The quad grid represents the membrane as a network of tension members. A
force density is axial force divided by edge length. The four corners have
alternating high and low elevations. All other nodes can move, including
those on the perimeter cables. The higher perimeter force density limits
how far the edges pull inwards. [Force density method](https://www.sciencedirect.com/science/article/pii/0045782574900450)

The script aligns each corner tie with the reaction at its corner. At the
pole head, the guy balances the horizontal force and the vertical pole
balances the remaining vertical force. The model uses metres and kilonewtons
in a prestress-only equilibrium with no applied loads. The reported forces
describe this discrete form-finding model, with the fabric represented by
its grid edges and the supports treated as axial members.
