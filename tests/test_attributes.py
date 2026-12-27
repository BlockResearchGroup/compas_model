import pytest

from compas.data import json_dumps
from compas.data import json_loads
from compas.geometry import Box
from compas.geometry import Translation
from compas_model.definitions import BeamDefinition
from compas_model.definitions import PlateDefinition
from compas_model.elements import Group
from compas_model.elements import PrimitiveElement
from compas_model.models import Model


def test_element_attributes_is_owned_and_round_trips():
    source = {"labels": ["P-01"], "fabrication": {"ready": True}}
    model = Model()
    assembly = model.add_element(Group(name="Assembly", attributes={"phase": "fitout"}))
    panel = model.add_element(PrimitiveElement(Box(), attributes=source), parent=assembly)

    source["fabrication"]["ready"] = False
    panel.attributes["labels"].append("temporary")
    panel.update_attributes({"batch": 2})

    expected = {"labels": ["P-01"], "fabrication": {"ready": True}, "batch": 2}
    for copied in (model.copy(), json_loads(json_dumps(model))):
        copied_panel = copied.element_by_guid(str(panel.guid))
        assert copied_panel.attributes == expected
        assert copied_panel.parent.attributes == {"phase": "fitout"}
        copied_panel.update_attributes({"batch": 3})
        assert panel.attributes == expected


def test_element_attributes_checks_json_values_before_an_edit():
    element = Group(attributes={"length": 2.5})
    with pytest.raises(ValueError, match="finite"):
        element.update_attributes({"length": float("nan")})
    with pytest.raises(TypeError, match="strings"):
        element.attributes = {"nested": {1: "not a string key"}}
    with pytest.raises(TypeError, match="JSON values"):
        element.attributes = {"geometry": Box()}
    assert element.attributes == {"length": 2.5}


def test_type_attribute_schema_reports_paths_and_survives_round_trip():
    model = Model()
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
    panel = model.add_definition(PlateDefinition(2, 1, 0.1, attribute_schema=schema))
    separate = model.add_definition(PlateDefinition(2, 1, 0.1))
    schema["required"].append("unrelated")
    model.add_instance(panel, attributes={"mark": "P-01", "fabrication": {"status": "cut"}})
    invalid = model.add_instance(panel, attributes={"mark": 19, "fabrication": {"status": "unknown"}})
    missing = model.add_instance(panel)
    model.add_instance(separate, attributes={"mark": 19})

    for copied in (model, model.copy(), json_loads(json_dumps(model))):
        issues = copied.validate_attributes()
        assert [(issue.element_guid, issue.path) for issue in issues] == [
            (str(invalid.guid), ("mark",)),
            (str(invalid.guid), ("fabrication", "status")),
            (str(missing.guid), ()),
        ]
        assert "required property" in issues[2].message
        copied.definition_by_guid(panel.guid).attribute_schema["required"].append("unrelated")
        assert copied.validate_attributes() == issues

    updated = model.update_definition(panel.guid, length=3)
    assert updated.attribute_schema == panel.attribute_schema
    assert len(model.validate_attributes()) == 3
    invalid.update_attributes({"mark": "P-02", "fabrication": {"status": "planned"}})
    missing.update_attributes({"mark": "P-03"})
    assert model.validate_attributes() == []


def test_attribute_schema_travels_with_definition():
    schema = {"required": ["part_mark"]}
    beam = BeamDefinition(4, 0.2, 0.4, attribute_schema=schema)
    for copied in (beam.copy(), json_loads(json_dumps(beam))):
        assert copied.attribute_schema == schema
        model = Model()
        model.add_definition(copied)
        instance = model.add_instance(copied)
        (issue,) = model.validate_attributes()
        assert issue.element_guid == str(instance.guid)

        copied.attribute_schema = {}
        assert copied.copy().attribute_schema == {}
        assert model.validate_attributes() == []
        assert beam.attribute_schema == schema


def test_definition_checks_attribute_schemas_and_resolves_local_refs():
    model = Model()
    panel = model.add_definition(PlateDefinition(2, 1, 0.1))
    schema = {"$defs": {"mark": {"type": "string"}}, "properties": {"mark": {"$ref": "#/$defs/mark"}}}
    panel.attribute_schema = schema
    with pytest.raises(ValueError, match="Invalid attribute schema"):
        panel.attribute_schema = {"properties": {"mark": {"type": "made-up-type"}}}
    assert panel.attribute_schema == schema

    instance = model.add_instance(panel, attributes={"mark": 1})
    (issue,) = model.validate_attributes()
    assert issue.path == ("mark",)
    panel.attribute_schema = {"$ref": "https://example.invalid/mark.json"}
    (issue,) = model.validate_attributes()
    assert "Unresolved attribute schema reference" in issue.message
    panel.attribute_schema = None
    assert model.validate_attributes() == []
    panel.attribute_schema = schema
    model.remove_element(instance)
    model.remove_definition(panel.guid)
    assert panel.attribute_schema == schema


def test_attributes_edits_preserve_geometry_revisions_and_contacts():
    model = Model()
    plate = model.add_definition(PlateDefinition(1, 1, 1))
    a = model.add_instance(plate, attributes={"part_mark": "P-01"})
    b = model.add_instance(plate, transformation=Translation.from_vector([1, 0, 0]))
    model.compute_contacts()
    (contact,) = model.contact_records_between(a, b)
    revision = a.geometry_revision
    geometry = a.final_geometry
    bvh = model.bvh

    a.update_attributes({"part_mark": "P-01A"})
    plate.attribute_schema = {"required": ["part_mark"]}
    (issue,) = model.validate_attributes()

    assert issue.element_guid == str(b.guid)
    assert a.geometry_revision == revision
    assert a.final_geometry is geometry
    assert model.bvh is bvh
    assert model.contact_records_between(a, b) == [contact]


def test_attributes_and_schema_are_optional_in_serialized_data():
    model = Model()
    plate = model.add_definition(PlateDefinition(2, 1, 0.1))
    group = model.add_group("Existing assembly")
    assert "attribute_schema" not in plate.__data__
    assert "attributes" not in group.__data__
    restored = json_loads(json_dumps(model))
    assert restored.element_by_guid(str(group.guid)).attributes == {}
    assert restored.definition_by_guid(plate.guid).attribute_schema is None
    assert restored.validate_attributes() == []
