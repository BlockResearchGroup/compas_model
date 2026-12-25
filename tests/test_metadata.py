import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.definitions import PlateDefinition
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model


def test_element_metadata_is_owned_and_round_trips():
    source = {"labels": ["P-01"], "fabrication": {"ready": True}}
    model = Model()
    assembly = model.add_element(Group(name="Assembly", metadata={"phase": "fitout"}))
    panel = model.add_element(PrimitiveElement(Box(), metadata=source), parent=assembly)

    source["fabrication"]["ready"] = False
    panel.metadata["labels"].append("temporary")
    panel.update_metadata({"batch": 2})

    expected = {"labels": ["P-01"], "fabrication": {"ready": True}, "batch": 2}
    for copied in (model.copy(), json_loads(json_dumps(model))):
        copied_panel = copied.element_by_guid(str(panel.guid))
        assert copied_panel.metadata == expected
        assert copied_panel.parent.metadata == {"phase": "fitout"}
        copied_panel.update_metadata({"batch": 3})
        assert panel.metadata == expected


def test_element_metadata_checks_json_values_before_an_edit():
    element = Group(metadata={"length": 2.5})
    with pytest.raises(ValueError, match="finite"):
        element.update_metadata({"length": float("nan")})
    with pytest.raises(TypeError, match="strings"):
        element.metadata = {"nested": {1: "not a string key"}}
    with pytest.raises(TypeError, match="JSON values"):
        element.metadata = {"geometry": Box()}
    assert element.metadata == {"length": 2.5}


def test_type_metadata_schema_reports_paths_and_survives_round_trip():
    model = Model()
    panel = model.add_definition(PlateDefinition(2, 1, 0.1))
    separate = model.add_definition(PlateDefinition(2, 1, 0.1))
    schema = {
        "type": "object",
        "properties": {
            "mark": {"type": "string"},
            "fabrication": {
                "type": "object",
                "properties": {"status": {"enum": ["planned", "cut"]}},
                "required": ["status"],
            },
        },
        "required": ["mark"],
    }
    model.set_metadata_schema(panel.guid, schema)
    schema["required"].append("unrelated")
    model.add_instance(panel, metadata={"mark": "P-01", "fabrication": {"status": "cut"}})
    invalid = model.add_instance(panel, metadata={"mark": 19, "fabrication": {"status": "unknown"}})
    missing = model.add_instance(panel)
    model.add_instance(separate, metadata={"mark": 19})

    for copied in (model, model.copy(), json_loads(json_dumps(model))):
        issues = copied.validate_metadata()
        assert [(issue.element_guid, issue.path) for issue in issues] == [
            (str(invalid.guid), ("mark",)),
            (str(invalid.guid), ("fabrication", "status")),
            (str(missing.guid), ()),
        ]
        assert "required property" in issues[2].message
        copied.metadata_schema_for(panel.guid)["required"].append("unrelated")
        assert copied.validate_metadata() == issues

    model.update_definition(panel.guid, length=3)
    assert len(model.validate_metadata()) == 3
    invalid.update_metadata({"mark": "P-02", "fabrication": {"status": "planned"}})
    missing.update_metadata({"mark": "P-03"})
    assert model.validate_metadata() == []


def test_schema_registration_checks_schemas_and_resolves_local_refs():
    model = Model()
    panel = model.add_definition(PlateDefinition(2, 1, 0.1))
    schema = {"$defs": {"mark": {"type": "string"}}, "properties": {"mark": {"$ref": "#/$defs/mark"}}}
    model.set_metadata_schema(panel.guid, schema)
    with pytest.raises(ValueError, match="Invalid metadata schema"):
        model.set_metadata_schema(panel.guid, {"properties": {"mark": {"type": "made-up-type"}}})
    assert model.metadata_schema_for(panel.guid) == schema

    instance = model.add_instance(panel, metadata={"mark": 1})
    (issue,) = model.validate_metadata()
    assert issue.path == ("mark",)
    model.set_metadata_schema(panel.guid, {"$ref": "https://example.invalid/mark.json"})
    (issue,) = model.validate_metadata()
    assert "Unresolved metadata schema reference" in issue.message
    model.set_metadata_schema(panel.guid, None)
    assert model.validate_metadata() == []
    model.set_metadata_schema(panel.guid, schema)
    model.remove_element(instance)
    model.remove_definition(panel.guid)
    assert "metadata_schemas" not in model.__data__


def test_metadata_edits_preserve_geometry_revisions_and_contacts():
    model = Model()
    plate = model.add_definition(PlateDefinition(1, 1, 1))
    a = model.add_instance(plate, metadata={"part_mark": "P-01"})
    b = model.add_instance(plate, transformation=Translation.from_vector([1, 0, 0]))
    model.compute_contacts()
    (contact,) = model.contact_records_between(a, b)
    revision = a.geometry_revision
    geometry = a.final_geometry
    bvh = model.bvh

    a.update_metadata({"part_mark": "P-01A"})
    model.set_metadata_schema(plate.guid, {"required": ["part_mark"]})
    (issue,) = model.validate_metadata()

    assert issue.element_guid == str(b.guid)
    assert a.geometry_revision == revision
    assert a.final_geometry is geometry
    assert model.bvh is bvh
    assert model.contact_records_between(a, b) == [contact]


def test_legacy_element_and_model_data_load_without_metadata_fields():
    model = Model()
    group = model.add_group("Existing assembly")
    assert "metadata_schemas" not in model.__data__
    assert "metadata" not in group.__data__
    restored = json_loads(json_dumps(model))
    assert restored.element_by_guid(str(group.guid)).metadata == {}
    assert restored.validate_metadata() == []
