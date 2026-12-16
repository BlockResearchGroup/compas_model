# Model Viewer Example

![The cross vault in the model viewer.](../assets/images/examples/model_viewer_window.png)

This example shows the model viewer with a model of realistic size: the 184
blocks of a cross vault and their contacts. The panel on the right shows the
model in four ways:

- **Hierarchy**: the spatial hierarchy of the model.
- **Collections**: four collections that group the blocks by quadrant.
- **Types**: the elements grouped by their class.
- **Interactions**: the pairs of elements in contact.

Selecting an element in a panel selects it in the view, and the panel below
shows its properties. Each contact is a separate scene object that can be
selected and hidden. The [model viewer](../background/viewer.md) background
page describes the viewer in detail.

```bash
python -m pip install "compas_model[viz]"
python examples/contact_detection/cross_vault_model_viewer.py
```

<!-- fmt:off -->
??? example "Source: `examples/contact_detection/cross_vault_model_viewer.py`"

    ```python
    --8<-- "examples/contact_detection/cross_vault_model_viewer.py"
    ```
<!-- fmt:on -->
