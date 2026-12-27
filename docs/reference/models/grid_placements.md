# Grids and placements

Create a grid with COMPAS Grid and register it with
[`Model.add_grid()`][compas_model.models.model.Model.add_grid]. Use `UVGrid` for two
coordinates or `UVWGrid` for three. `CartesianGrid` takes an orthonormal
COMPAS frame.

- Use `grid.node(u, v)` or `grid.node(u, v, w)` to place an element at a labelled node.
- Use `grid.span(start, end)` to orient an element along an axis. Use `at=0.5`
  to place it at the midpoint.
- Use `grid.face(corner, x_end, y_end)` to orient an element along two ordered
  grid directions. Use `at=(0, 0)` to place it at the supplied corner.

Pass the placement to `Model.add_element()`, `Model.add_instance()`, or
`Model.set_grid_placement()`. The placement frame is relative to the element's
parent. Move a registered mark with
[`Model.move_grid_mark()`][compas_model.models.model.Model.move_grid_mark] to update
affected placements and their dependent geometry.

Adding a model to a scene creates a **Grids** group for grids used by element
placements. Each grid appears once per distinct parent coordinate system.
Add the model to the scene again after editing its grids or placement frames
to regenerate their occurrences.

See the [tutorial](../../tutorial.md#place-elements-on-a-grid) for a complete example.
