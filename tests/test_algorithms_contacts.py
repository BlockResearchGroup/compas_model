import pytest
import numpy as np
from compas.data import json_dumps
from compas.data import json_loads
from compas.datastructures import Mesh
from compas.geometry import Box
from compas.geometry import Brep
from compas.geometry import Frame
from compas.geometry import Polygon
from compas.geometry import area_polygon
from compas.plugins import PluginNotInstalledError
from compas.tolerance import TOL

from compas_model.algorithms import brep_brep_contacts
from compas_model.algorithms import mesh_mesh_contacts
from compas_model.algorithms.contacts import is_opposite_normal_normal
from compas_model.algorithms.contacts import is_opposite_vector_vector
from compas_model.algorithms.contacts import polygon_polygon_overlap
from compas.geometry import PlanarRegion
from compas_model.interactions import Contact


CONTACT_CASES = [
    ([1, 0, 0], 1),
    ([0, 1, 0], 1),
    ([0, 0, 1], 1),
    ([1, 0.5, 0], 0.5),
    ([1, 0, 0.5], 0.5),
    ([1, 0.5, 0.5], 0.25),
    ([0.5, 1, 0], 0.5),
    ([0, 1, 0.5], 0.5),
    ([0.5, 1, 0.5], 0.25),
    ([0.5, 0, 1], 0.5),
    ([0, 0.5, 1], 0.5),
    ([0.5, 0.5, 1], 0.25),
]


def test_opposite_vector_predicates_preserve_numpy_boolean_results():
    u = [np.float64(1), np.float64(0), np.float64(0)]
    v = [np.float64(-1), np.float64(0), np.float64(0)]

    vector_result = is_opposite_vector_vector(u, v)
    normal_result = is_opposite_normal_normal(u, v)

    assert type(vector_result) is np.bool_
    assert type(normal_result) is np.bool_
    assert vector_result
    assert normal_result


def test_polygon_overlap_accepts_numpy_point_and_normal_arrays():
    boundary = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]])
    normal = np.array([0.0, 0.0, 1.0])

    regions = polygon_polygon_overlap(boundary, boundary, normal, tolerance=1e-6, minimum_area=0.0)

    assert len(regions) == 1
    assert TOL.is_close(regions[0].area, 1.0)


@pytest.mark.parametrize(("vector", "size"), CONTACT_CASES)
def test_mesh_mesh_contacts(vector, size):
    box1 = Box(1, 1, 1)
    box2 = Box(1, 1, 1)
    box2.translate(vector)

    box1_mesh = box1.to_polygonal_surface().to_mesh()
    box2_mesh = box2.to_polygonal_surface().to_mesh()
    contacts = mesh_mesh_contacts(box1_mesh, box2_mesh)

    assert len(contacts) == 1
    assert TOL.is_close(contacts[0].size, size)


@pytest.mark.parametrize(("vector", "size"), CONTACT_CASES)
def test_brep_brep_contacts(vector, size, require_brep):
    box1 = Box(1, 1, 1)
    box2 = Box(1, 1, 1)
    box2.translate(vector)

    contacts = brep_brep_contacts(box1.to_brep(), box2.to_brep())

    assert len(contacts) == 1
    assert TOL.is_close(contacts[0].size, size)


@pytest.mark.parametrize("representation", ["mesh", "brep"])
def test_contacts_exclude_edge_only_contact(representation, request):
    if representation == "brep":
        request.getfixturevalue("require_brep")

    box1 = Box(1, 1, 1)
    box2 = Box(1, 1, 1)
    box2.translate([1, 1, 0])

    if representation == "mesh":
        assert mesh_mesh_contacts(box1.to_polygonal_surface().to_mesh(), box2.to_polygonal_surface().to_mesh()) == []
    else:
        assert brep_brep_contacts(box1.to_brep(), box2.to_brep()) == []


def test_mesh_contacts_return_disconnected_regions_separately():
    u_points = [(0, 0, 0), (3, 0, 0), (3, 3, 0), (2, 3, 0), (2, 1, 0), (1, 1, 0), (1, 3, 0), (0, 3, 0)]
    bar_points = [(-1, 2, 0), (-1, 2.5, 0), (4, 2.5, 0), (4, 2, 0)]
    u_mesh = Mesh.from_vertices_and_faces(u_points, [list(range(len(u_points)))])
    bar_mesh = Mesh.from_vertices_and_faces(bar_points, [list(range(len(bar_points)))])

    contacts = mesh_mesh_contacts(u_mesh, bar_mesh, minimum_area=0.01)
    repeated = mesh_mesh_contacts(u_mesh, bar_mesh, minimum_area=0.01)

    assert len(contacts) == 2
    assert all(TOL.is_close(contact.size, 0.5) for contact in contacts)
    assert [contact.frame.point for contact in contacts] == [contact.frame.point for contact in repeated]
    assert sorted(contact.frame.point.x for contact in contacts) == pytest.approx([0.5, 2.5])


def test_mesh_contacts_apply_coplanarity_tolerance():
    source = Mesh.from_vertices_and_faces([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [[0, 1, 2, 3]])
    target = Mesh.from_vertices_and_faces([(0, 0, 0.0005), (0, 1, 0.0005), (1, 1, 0.0005), (1, 0, 0.0005)], [[0, 1, 2, 3]])

    assert mesh_mesh_contacts(source, target, tolerance=0.0001) == []
    assert len(mesh_mesh_contacts(source, target, tolerance=0.001)) == 1


def test_mesh_contacts_skip_nonplanar_polygon_faces():
    points = [(0, 0, 0), (1, 0, 0), (1, 1, 0.1), (0, 1, 0)]
    source = Mesh.from_vertices_and_faces(points, [[0, 1, 2, 3]])
    target = Mesh.from_vertices_and_faces(points, [[3, 2, 1, 0]])

    assert mesh_mesh_contacts(source, target, tolerance=0.001) == []


def test_contact_region_is_authoritative_and_serializable():
    exterior = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    hole = Polygon([[1, 1, 0], [1, 3, 0], [3, 3, 0], [3, 1, 0]])
    region = PlanarRegion(exterior, holes=[hole])
    contact = Contact(region=region, frame=Frame.worldXY())
    restored = json_loads(json_dumps(contact))

    assert contact.region is region
    assert isinstance(restored, Contact)
    assert isinstance(restored.geometry, PlanarRegion)
    assert restored.geometry is restored.region
    assert restored.frame == Frame.worldXY()
    assert len(restored.holes) == 1
    assert TOL.is_close(restored.size, 12.0)
    mesh = restored.mesh
    assert sum(area_polygon(mesh.face_coordinates(face)) for face in mesh.faces()) == pytest.approx(12.0)


def test_contact_loads_legacy_region_with_its_frame():
    exterior = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    hole = Polygon([[1, 1, 0], [1, 3, 0], [3, 3, 0], [3, 1, 0]])
    frame = Frame([1, 2, 0], [0, 1, 0], [-1, 0, 0])
    legacy = {
        "dtype": "compas_model.geometry/PlanarRegion",
        "data": {"exterior": exterior, "holes": [hole], "frame": frame},
    }
    payload = Contact(PlanarRegion(exterior)).__jsondump__()
    payload["data"] = {"name": "Legacy contact", "region": legacy}

    restored = json_loads(json_dumps(payload))

    assert isinstance(restored.region, PlanarRegion)
    assert restored.frame == frame
    assert restored.size == pytest.approx(12.0)
    assert len(restored.holes) == 1


def test_contact_requires_a_planar_region_and_does_not_serialize_derived_mesh():
    polygon = Polygon([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]])

    with pytest.raises(TypeError, match="PlanarRegion"):
        Contact(polygon)  # type: ignore[arg-type]

    region = PlanarRegion(polygon)
    contact = Contact(region)
    contact.mesh

    assert contact.frame.zaxis.dot(polygon.plane.normal) > 0
    assert contact.__data__ == {"name": contact.name, "region": contact.region, "frame": contact.frame}


def test_contact_brep_preserves_holes_and_net_area(require_brep):
    exterior = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    hole = Polygon([[1, 1, 0], [1, 3, 0], [3, 3, 0], [3, 1, 0]])
    contact = Contact(region=PlanarRegion(exterior, holes=[hole]))

    assert type(contact.brep) is Brep
    assert TOL.is_close(contact.brep.area, contact.size)
    assert len(contact.brep.faces) == 1
    assert len(contact.brep.loops) == 2


def test_contact_brep_reports_missing_optional_backend(monkeypatch):
    region = PlanarRegion(Polygon([[0, 0, 0], [1, 0, 0], [1, 1, 0]]))
    contact = Contact(region)

    def unavailable(*args, **kwargs):
        raise PluginNotInstalledError

    monkeypatch.setattr(Brep, "from_polygon", unavailable)

    with pytest.raises(ImportError, match="COMPAS geometry backend"):
        contact.brep


def test_brep_contacts_preserve_holes_and_net_area(require_brep):
    exterior = Polygon([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]])
    hole = Polygon([[1, 1, 0], [1, 3, 0], [3, 3, 0], [3, 1, 0]])
    source = Contact(region=PlanarRegion(exterior, holes=[hole])).brep
    target = Polygon([[0, 4, 0], [4, 4, 0], [4, 0, 0], [0, 0, 0]]).to_brep()

    contacts = brep_brep_contacts(source, target, minimum_area=0.01)

    assert len(contacts) == 1
    assert len(contacts[0].holes) == 1
    assert TOL.is_close(contacts[0].size, 12.0)
    mesh = contacts[0].mesh
    assert sum(area_polygon(mesh.face_coordinates(face)) for face in mesh.faces()) == pytest.approx(12.0)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"tolerance": -1}, "tolerance"),
        ({"minimum_area": -1}, "minimum area"),
    ],
)
def test_contacts_reject_invalid_options(kwargs, message):
    mesh = Box(1, 1, 1).to_polygonal_surface().to_mesh()
    with pytest.raises(ValueError, match=message):
        mesh_mesh_contacts(mesh, mesh, **kwargs)
