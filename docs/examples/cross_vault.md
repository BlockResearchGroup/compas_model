# Inspect contacts in a masonry cross vault

Find the block with the most contacting neighbours in a masonry cross vault,
then inspect the faces through which it meets those neighbours. Each object in
the OBJ file represents one block.

![Masonry cross vault in COMPAS Desktop, showing the contact surfaces around one block](../assets/examples/cross-vault/cross-vault.png)

Download the [script](../assets/examples/cross-vault/cross_vault.py) and the
[vault geometry](../assets/examples/cross-vault/cross_vault.obj) into the same
directory. Install the [Desktop extra](../installation.md#desktop-viewer) and
run `python cross_vault.py`. Add `--no-viewer` to print the contact summary in a
headless session.

## Script

<!-- fmt:off -->
```python
--8<-- "docs/assets/examples/cross-vault/cross_vault.py"
```
<!-- fmt:on -->

The script interprets the OBJ coordinates as millimetres. It preserves the
polygonal block faces for the planar contact query. In the viewer, red surfaces
show the computed contacts around the outlined block.

Select a filled block and change **Base color** in **Object Settings** to
recolor its faces. For an outlined block, change **Edge color** or enable
**Show faces** to display the fill.
