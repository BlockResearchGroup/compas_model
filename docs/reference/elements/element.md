# Element and Feature

## Serializing custom elements

An element's `__data__` is built from its constructor parameters that accept
keyword arguments. Expose each parameter as an attribute or property with
the same name. The serializer reads the current values when saving or copying
an element. When a constructor forwards `**kwargs`, it also includes parameters
from the base constructor.

Override `__data__` when an element needs a different representation. For
example, a parametric element can remove the base `geometry` entry if its own
parameters already determine the geometry.

```python
@property
def __data__(self):
    data = super().__data__
    data.pop("geometry", None)
    return data
```

::: compas_model.elements.element
