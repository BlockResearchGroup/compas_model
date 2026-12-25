# Assemble a masonry arch from block types

Build a semicircular masonry arch from ten identical wedge-shaped blocks
(voussoirs), a wider keystone, and two springing piers. Each repeated
block refers to a shared definition and has its own radial placement.

![Masonry arch in COMPAS Desktop with repeated sandstone voussoirs, a wider ochre keystone, and two grey piers](../assets/examples/masonry-arch/masonry-arch.png)

Download the [script](../assets/examples/masonry-arch/masonry_arch.py),
install the [Desktop extra](../installation.md#desktop-viewer), and run
`python masonry_arch.py`. Add `--no-viewer` to print the number of contact
joints and the two keystone joint areas headlessly.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/masonry-arch/masonry_arch.py"
```
<!-- fmt:on -->

`VoussoirDefinition` generates a faceted block from its radius, thickness,
depth, and angle. The standard blocks each turn through 16°, and the keystone
fills the remaining 20°. The contact query finds 12 joints, including the
two springings. Each keystone joint measures 0.252 m².

In Desktop, turn on **Contacts** in the Scene tree and isolate that group to
inspect the two radial faces at the crown.

Changing a block's **Base color** also updates its automatic edge color.
Use **Auto** beside **Edge color** to restore that behavior after setting
an explicit edge color.
