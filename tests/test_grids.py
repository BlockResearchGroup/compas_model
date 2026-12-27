import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Frame
from compas.geometry import Translation
from compas_model.definitions import PlateDefinition
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model

try:
    from compas_grid.cartesian import CartesianGrid
    from compas_grid.linear import UVGrid
except ModuleNotFoundError as error:
    if error.name not in {"compas_grid", "compas_grid.cartesian", "compas_grid.linear"}:
        raise
    pytest.skip("Requires the COMPAS Grid spatial API.", allow_module_level=True)


def test_model_resolves_grid_placements_in_an_oriented_frame():
    model = Model()
    grid = model.add_grid(
        CartesianGrid(
            u={"A": 0, "C": 7, "B": 4},
            v={"1": -1, "2": 2},
            w={"L1": 0, "L2": 3},
            frame=Frame([10, 20, 30], [0, 1, 0], [0, 0, 1]),
        )
    )
    assert tuple(grid.marks("u")) == ("A", "B", "C")
    origin = ("A", "1", "L1")
    upper = ("A", "1", "L2")
    other_side = ("C", "1", "L1")
    element = model.add_element(PrimitiveElement(Box()), placement=grid.node(*origin))
    assert list(element.frame.point) == pytest.approx((10, 20, 29))

    model.set_grid_placement(element, grid.span(origin, upper))
    column = element.frame
    assert list(column.xaxis) == pytest.approx((1, 0, 0))
    assert list(column.yaxis) == pytest.approx((0, 1, 0))

    model.set_grid_placement(element, grid.span(other_side, origin))
    beam = element.frame
    assert list(beam.point) == pytest.approx((10, 27, 29))
    assert list(beam.xaxis) == pytest.approx((0, -1, 0))
    assert list(beam.zaxis) == pytest.approx((1, 0, 0))

    model.set_grid_placement(element, grid.face(origin, other_side, upper))
    face = element.frame
    assert list(face.point) == pytest.approx((11.5, 23.5, 29))
    assert list(face.zaxis) == pytest.approx((0, 0, -1))


def test_grid_rejects_bad_marks_and_placements_before_changing_the_model():
    with pytest.raises(ValueError, match="distinct"):
        CartesianGrid({"A": 0, "B": 0}, {"1": 0}, {"L1": 0})

    model = Model()
    grid = model.add_grid(CartesianGrid({"A": 0, "B": 1}, {"1": 0, "2": 1}, {"L1": 0}))
    origin = ("A", "1", "L1")
    element = PrimitiveElement(Box())
    with pytest.raises(ValueError, match="exactly one"):
        model.add_element(element, placement=grid.span(origin, ("B", "2", "L1")))
    with pytest.raises(ValueError, match="different axes"):
        model.add_element(element, placement=grid.face(origin, ("B", "1", "L1"), ("B", "1", "L1")))
    with pytest.raises(KeyError, match="missing"):
        model.add_element(element, placement=grid.node("missing", "1", "L1"))
    assert not list(model.elements())

    model.add_element(element, placement=grid.node(*origin))
    revision = element.geometry_revision
    with pytest.raises(ValueError, match="cannot cross"):
        model.move_grid_mark(grid.guid, "u", "A", 2)
    with pytest.raises(ValueError, match="finite"):
        model.move_grid_mark(grid.guid, "u", "A", float("inf"))
    assert model.grid_by_guid(grid.guid) is grid
    assert element.geometry_revision == revision


def test_grid_edits_expire_affected_contacts_and_preserve_authored_links():
    model = Model()
    grid = model.add_grid(CartesianGrid({"A": 0, "B": 1, "C": 4, "D": 5}, {"1": 0}, {"L1": 0}))
    plate = model.add_definition(PlateDefinition(1, 1, 1))
    a, b, c, d = [model.add_instance(plate, placement=grid.node(label, "1", "L1")) for label in ("A", "B", "C", "D")]
    authored = model.add_interaction(a, b)
    model.compute_contacts()
    (affected,) = model.contact_records_between(a, b)
    (unaffected,) = model.contact_records_between(c, d)

    prior_bvh = model.bvh
    cached_geometry = c.finalgeometry
    affected_guid = b.guid
    model.move_grid_mark(grid.guid, "u", "B", 1.5)

    assert model.element_by_guid(str(affected_guid)) is b
    assert b.frame.point.x == pytest.approx(1.5)
    assert model.bvh is not prior_bvh
    assert model.contact_records_between(a, b) == []
    assert model.interaction_records_between(a, b) == [authored]
    assert model.contact_records_between(c, d) == [unaffected]
    assert c.finalgeometry is cached_geometry
    assert affected not in model.contact_records()


def test_grid_placement_composes_with_parent_and_local_transformations():
    model = Model()
    model.transformation = Translation.from_vector([100, 0, 0])
    grid = model.add_grid(CartesianGrid({"A": 0, "B": 3}, {"1": 0}, {"L1": 0}))
    parent = model.add_element(
        Group(transformation=Translation.from_vector([0, 10, 0])),
        placement=grid.node("B", "1", "L1"),
    )
    box = model.add_element(
        PrimitiveElement(Box(), transformation=Translation.from_vector([0, 2, 1])),
        parent=parent,
    )
    assert list(box.finalgeometry.centroid) == pytest.approx((103, 12, 1))
    model.move_grid_mark(grid.guid, "u", "B", 4)
    assert list(box.finalgeometry.centroid) == pytest.approx((104, 12, 1))

    model.set_grid_placement(box, grid.span(("B", "1", "L1"), ("A", "1", "L1")))
    assert list(box.finalgeometry.centroid) == pytest.approx((108, 8, 1))
    model.set_grid_placement(box, None)
    assert list(box.finalgeometry.centroid) == pytest.approx((104, 12, 1))


def test_grid_placements_round_trip_copy_and_remove():
    model = Model()
    grid = model.add_grid(CartesianGrid({"A": 0, "B": 3}, {"1": 0}, {"L1": 0}))
    box = model.add_element(PrimitiveElement(Box()), placement=grid.node("B", "1", "L1"))
    for copied in (model.copy(), json_loads(json_dumps(model))):
        copied_box = copied.element_by_guid(str(box.guid))
        assert copied.placement_of(copied_box).nodes == (("B", "1", "L1"),)
        assert copied.grid_by_guid(grid.guid) is not grid
        copied.move_grid_mark(grid.guid, "u", "B", 4)
        assert copied_box.frame.point.x == pytest.approx(4)
        assert box.frame.point.x == pytest.approx(3)

        assert list(copied_box.finalgeometry.centroid) == pytest.approx((4, 0, 0))
        copied.remove_element(copied_box)
        copied.add_element(copied_box)
        assert copied.placement_of(copied_box) is None
        assert list(copied_box.finalgeometry.centroid) == pytest.approx((0, 0, 0))


def test_moving_far_end_of_a_span_preserves_its_start_placement_and_size():
    model = Model()
    grid = model.add_grid(CartesianGrid({"A": 0, "B": 3}, {"1": 0}, {"L1": 0}))
    box = model.add_element(PrimitiveElement(Box()), placement=grid.span(("A", "1", "L1"), ("B", "1", "L1")))
    geometry = box.finalgeometry
    model.move_grid_mark(grid.guid, "u", "B", 4)
    assert box.finalgeometry is geometry


def test_grid_span_anchor_on_a_skew_uv_grid_round_trips_and_follows_mark_edits():
    model = Model()
    grid = model.add_grid(UVGrid({"A": 0}, {"1": 0, "2": 4}, v_direction=(0.6, 0.8, 0)))
    box = model.add_element(PrimitiveElement(Box()), placement=grid.span(("A", "1"), ("A", "2"), at=0.5))
    loaded = json_loads(json_dumps(model))
    loaded_box = loaded.element_by_guid(str(box.guid))
    assert loaded.placement_of(loaded_box).at == 0.5
    assert list(loaded_box.frame.point) == pytest.approx((1.2, 1.6, 0))
    assert list(loaded_box.frame.xaxis) == pytest.approx((0.6, 0.8, 0))

    loaded.move_grid_mark(grid.guid, "v", "2", 6)
    assert list(loaded_box.finalgeometry.centroid) == pytest.approx((1.8, 2.4, 0))
