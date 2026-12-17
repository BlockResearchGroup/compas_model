import json

import pytest

from compas.data import json_dumps
from compas.geometry import Box
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Polygon
from compas.geometry import Sphere
from compas.geometry import Translation
from compas_model.elements import Group
from compas_model.elements import MeshElement
from compas_model.elements import PrimitiveElement
from compas_model.geometry import PlanarRegion
from compas_model.interactions import Contact
from compas_model.materials import Concrete
from compas_model.materials import Steel
from compas_model.materials import Timber
from compas_model.models import Model
from compas_model.modifiers import Modifier

compas_pb = pytest.importorskip("compas_pb")


def roundtrip(obj):
    return compas_pb.pb_load_bts(compas_pb.pb_dump_bts(obj))


def box_mesh(x=0.0):
    return Box(frame=Frame([x, 0, 0])).to_polygonal_surface().to_mesh()


def build_model():
    model = Model(name="assembly")
    model.transformation = Translation.from_vector([0, 0, 1])

    concrete = Concrete(30, name="C30")
    steel = Steel(355, 510, name="S355")
    model.add_material(concrete)
    model.add_material(steel)
    model.add_material(Timber(name="GL24h"))

    group = model.add_group("floor")
    a = model.add_element(MeshElement(box_mesh(), name="a"), parent=group, material=concrete)
    b = model.add_element(MeshElement(box_mesh(1.0), name="b"), parent=group, material=steel)
    a.transformation = Translation.from_vector([0, 0, 0.5])
    c = model.add_element(PrimitiveElement(Sphere(0.5), name="c"))

    model.add_collection("primary", attributes={"phase": 1, "label": "A"}).add_elements([a, c])

    region = PlanarRegion(Polygon([Point(0.5, -0.5, -0.5), Point(0.5, 0.5, -0.5), Point(0.5, 0.5, 0.5), Point(0.5, -0.5, 0.5)]))
    model.set_contacts(a, b, [Contact(region, name="interface")])
    model.add_interaction(b, c)
    model.add_modifier(c, a, Modifier(name="noop"))
    return model


def as_json(value):
    return json.loads(json_dumps(value))


def without_guids(value):
    # compas_pb carries no guids of core geometry, and restores an unnamed transformation with an empty name.
    if isinstance(value, dict):
        return {key: without_guids(item) for key, item in value.items() if key != "guid" and not (key == "name" and item == "")}
    if isinstance(value, (list, tuple)):
        return [without_guids(item) for item in value]
    return value


def test_model_roundtrip_reproduces_data_keyed_by_guid():
    model = build_model()

    restored = roundtrip(model)

    assert type(restored) is Model
    assert restored.guid == model.guid
    assert restored.name == "assembly"
    assert without_guids(as_json(restored)) == without_guids(as_json(model))


def test_model_roundtrip_keeps_types_and_references():
    model = build_model()

    restored = roundtrip(model)

    assert isinstance(restored.transformation, Translation)
    groups = [element for element in restored.elements() if isinstance(element, Group)]
    assert [group.name for group in groups] == ["floor"]
    a = next(element for element in restored.elements() if element.name == "a")
    assert isinstance(a.material, Concrete)
    assert a.material.fck == 30
    assert isinstance(a.transformation, Translation)
    contacts = [contact for record in restored.interaction_records() for contact in getattr(record, "contacts", [])]
    assert [contact.name for contact in contacts] == ["interface"]
    assert contacts[0].region.area == pytest.approx(1.0)


@pytest.mark.parametrize(
    "obj",
    [
        Concrete(30, density=2400, name="C30"),
        Steel(355, 510),
        Timber(name="GL24h"),
        MeshElement(box_mesh(), name="block"),
        PrimitiveElement(Sphere(0.5)),
        Modifier(name="noop"),
        Contact(PlanarRegion(Polygon([Point(0, 0, 0), Point(1, 0, 0), Point(1, 1, 0)]), name="r"), name="c"),
    ],
)
def test_part_roundtrip(obj):
    restored = roundtrip(obj)

    assert type(restored) is type(obj)
    assert str(restored.guid) == str(obj.guid)
    assert without_guids(as_json(restored)) == without_guids(as_json(obj))
