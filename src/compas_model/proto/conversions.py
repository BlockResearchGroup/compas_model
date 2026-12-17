"""Protobuf serializers of compas_model, for compas_pb.

compas_pb discovers this module through the ``compas_pb.plugins`` entry point,
so ``compas_pb.pb_dump_bts`` and ``pb_load_bts`` carry models and their parts
as the messages of ``model.proto``. compas_pb is not a dependency of
compas_model: without it, this module is never imported.

Each message mirrors the ``__data__`` of its class, and objects are rebuilt
with ``__from_data__``, so a round trip reproduces the JSON data of the
original.
"""

from uuid import UUID

from compas_pb.conversions import frame_from_pb
from compas_pb.conversions import frame_to_pb
from compas_pb.conversions import mesh_from_pb
from compas_pb.conversions import mesh_to_pb
from compas_pb.conversions import polygon_from_pb
from compas_pb.conversions import polygon_to_pb
from compas_pb.core import _deserialize_any
from compas_pb.core import _deserialize_dict
from compas_pb.core import _serialize_dict
from compas_pb.core import _serializer_any
from compas_pb.generated import message_pb2
from compas_pb.registry import pb_deserializer
from compas_pb.registry import pb_serializer

from compas_model.elements import BrepElement
from compas_model.elements import Feature
from compas_model.elements import Group
from compas_model.elements import MeshElement
from compas_model.elements import PrimitiveElement
from compas_model.geometry import PlanarRegion
from compas_model.interactions import Contact
from compas_model.interactions import ContactRecord
from compas_model.interactions import InteractionRecord
from compas_model.interactions import ModifierRecord
from compas_model.materials import Concrete
from compas_model.materials import Material
from compas_model.materials import Steel
from compas_model.materials import Timber
from compas_model.models import Collection
from compas_model.models import Model
from compas_model.modifiers import BrepDifferenceModifier
from compas_model.modifiers import Modifier

from . import model_pb2

# =============================================================================
# Helpers
# =============================================================================


def _fill_identity(proto_data, obj):
    proto_data.guid = str(obj.guid)
    if obj._name is not None:
        proto_data.name = obj.name


def _restore_identity(obj, proto_data):
    if proto_data.HasField("name"):
        obj.name = proto_data.name
    if proto_data.HasField("guid"):
        obj._guid = UUID(proto_data.guid)
    return obj


def _fill_map(dest, values):
    if values:
        dest.MergeFrom(_serialize_dict(values).items)


def _read_map(source):
    wrapper = message_pb2.DictData()
    wrapper.items.MergeFrom(source)
    return _deserialize_dict(wrapper)


def _fill_optional_any(dest, value):
    if value is not None:
        dest.CopyFrom(_serializer_any(value))


def _read_optional_any(proto_data, field):
    return _deserialize_any(getattr(proto_data, field)) if proto_data.HasField(field) else None


def _optional(proto_data, field):
    return getattr(proto_data, field) if proto_data.HasField(field) else None


# =============================================================================
# Model
# =============================================================================


@pb_serializer(Model)
def model_to_pb(model: Model) -> model_pb2.ModelData:
    proto_data = model_pb2.ModelData()
    _fill_identity(proto_data, model)
    data = model.__data__
    proto_data.unit = data["unit"]
    _fill_optional_any(proto_data.transformation, data["transformation"])
    proto_data.elements.extend(_serializer_any(element) for element in data["elements"].values())
    proto_data.materials.extend(_serializer_any(material) for material in data["materials"].values())
    for collection in data["collections"].values():
        proto_data.collections.append(collection_to_pb(collection))
    proto_data.interactions.extend(_serializer_any(record) for record in data["interactions"].values())
    for entry in data["hierarchy"]:
        proto_entry = proto_data.hierarchy.add()
        proto_entry.element = entry["element"]
        if entry["parent"] is not None:
            proto_entry.parent = entry["parent"]
        if entry["name"] is not None:
            proto_entry.name = entry["name"]
        _fill_map(proto_entry.attributes, entry["attributes"])
    return proto_data


@pb_deserializer(model_pb2.ModelData)
def model_from_pb(proto_data: model_pb2.ModelData) -> Model:
    def by_guid(objects):
        return {str(obj.guid): obj for obj in objects}

    data = {
        "unit": proto_data.unit,
        "transformation": _read_optional_any(proto_data, "transformation"),
        "elements": by_guid(_deserialize_any(element) for element in proto_data.elements),
        "materials": by_guid(_deserialize_any(material) for material in proto_data.materials),
        "collections": by_guid(collection_from_pb(collection) for collection in proto_data.collections),
        "interactions": by_guid(_deserialize_any(record) for record in proto_data.interactions),
        "hierarchy": [
            {
                "element": entry.element,
                "parent": _optional(entry, "parent"),
                "name": _optional(entry, "name"),
                "attributes": _read_map(entry.attributes),
            }
            for entry in proto_data.hierarchy
        ],
    }
    return _restore_identity(Model.__from_data__(data), proto_data)


@pb_serializer(Collection)
def collection_to_pb(collection: Collection) -> model_pb2.CollectionData:
    proto_data = model_pb2.CollectionData()
    _fill_identity(proto_data, collection)
    data = collection.__data__
    proto_data.element_guids.extend(data["element_guids"])
    _fill_map(proto_data.attributes, data["attributes"])
    return proto_data


@pb_deserializer(model_pb2.CollectionData)
def collection_from_pb(proto_data: model_pb2.CollectionData) -> Collection:
    data = {"name": _optional(proto_data, "name"), "element_guids": list(proto_data.element_guids), "attributes": _read_map(proto_data.attributes)}
    return _restore_identity(Collection.__from_data__(data), proto_data)


# =============================================================================
# Elements
# =============================================================================


def _fill_element(dest, element):
    _fill_identity(dest, element)
    data = element.__data__
    _fill_optional_any(dest.transformation, data["transformation"])
    dest.features.extend(_serializer_any(feature) for feature in data["features"])
    if data["material"] is not None:
        dest.material = data["material"]
    return data


def _element_data(proto_element):
    return {
        "name": _optional(proto_element, "name"),
        "transformation": _read_optional_any(proto_element, "transformation"),
        "features": [_deserialize_any(feature) for feature in proto_element.features],
        "material": _optional(proto_element, "material"),
    }


@pb_serializer(Group)
def group_to_pb(group: Group) -> model_pb2.GroupData:
    proto_data = model_pb2.GroupData()
    _fill_element(proto_data.element, group)
    return proto_data


@pb_deserializer(model_pb2.GroupData)
def group_from_pb(proto_data: model_pb2.GroupData) -> Group:
    return _restore_identity(Group.__from_data__(_element_data(proto_data.element)), proto_data.element)


@pb_serializer(MeshElement)
def mesh_element_to_pb(element: MeshElement) -> model_pb2.MeshElementData:
    proto_data = model_pb2.MeshElementData()
    data = _fill_element(proto_data.element, element)
    proto_data.geometry.CopyFrom(mesh_to_pb(data["geometry"]))
    return proto_data


@pb_deserializer(model_pb2.MeshElementData)
def mesh_element_from_pb(proto_data: model_pb2.MeshElementData) -> MeshElement:
    data = _element_data(proto_data.element)
    data["geometry"] = mesh_from_pb(proto_data.geometry)
    return _restore_identity(MeshElement.__from_data__(data), proto_data.element)


@pb_serializer(BrepElement)
def brep_element_to_pb(element: BrepElement) -> model_pb2.BrepElementData:
    proto_data = model_pb2.BrepElementData()
    data = _fill_element(proto_data.element, element)
    proto_data.geometry.CopyFrom(_serializer_any(data["geometry"]))
    return proto_data


@pb_deserializer(model_pb2.BrepElementData)
def brep_element_from_pb(proto_data: model_pb2.BrepElementData) -> BrepElement:
    data = _element_data(proto_data.element)
    data["geometry"] = _deserialize_any(proto_data.geometry)
    return _restore_identity(BrepElement.__from_data__(data), proto_data.element)


@pb_serializer(PrimitiveElement)
def primitive_element_to_pb(element: PrimitiveElement) -> model_pb2.PrimitiveElementData:
    proto_data = model_pb2.PrimitiveElementData()
    data = _fill_element(proto_data.element, element)
    proto_data.primitive.CopyFrom(_serializer_any(data["primitive"]))
    return proto_data


@pb_deserializer(model_pb2.PrimitiveElementData)
def primitive_element_from_pb(proto_data: model_pb2.PrimitiveElementData) -> PrimitiveElement:
    data = _element_data(proto_data.element)
    data["primitive"] = _deserialize_any(proto_data.primitive)
    return _restore_identity(PrimitiveElement.__from_data__(data), proto_data.element)


@pb_serializer(Feature)
def feature_to_pb(feature: Feature) -> model_pb2.FeatureData:
    proto_data = model_pb2.FeatureData()
    _fill_identity(proto_data, feature)
    return proto_data


@pb_deserializer(model_pb2.FeatureData)
def feature_from_pb(proto_data: model_pb2.FeatureData) -> Feature:
    return _restore_identity(Feature(), proto_data)


# =============================================================================
# Materials
# =============================================================================


def _material_to_pb(material, proto_data, fields=()):
    _fill_identity(proto_data, material)
    data = material.__data__
    for field in fields:
        if data[field] is not None:
            setattr(proto_data, field, data[field])
    return proto_data


def _material_from_pb(cls, proto_data, fields=()):
    data = {"name": _optional(proto_data, "name")}
    data.update({field: _optional(proto_data, field) for field in fields})
    return _restore_identity(cls.__from_data__(data), proto_data)


_STEEL = ("fy", "fu")
_CONCRETE = ("fck", "fck_cube", "fcm", "fctm", "Ecm", "density", "poisson")


@pb_serializer(Material)
def material_to_pb(material: Material) -> model_pb2.MaterialData:
    return _material_to_pb(material, model_pb2.MaterialData())


@pb_deserializer(model_pb2.MaterialData)
def material_from_pb(proto_data: model_pb2.MaterialData) -> Material:
    return _material_from_pb(Material, proto_data)


@pb_serializer(Timber)
def timber_to_pb(material: Timber) -> model_pb2.TimberData:
    return _material_to_pb(material, model_pb2.TimberData())


@pb_deserializer(model_pb2.TimberData)
def timber_from_pb(proto_data: model_pb2.TimberData) -> Timber:
    return _material_from_pb(Timber, proto_data)


@pb_serializer(Steel)
def steel_to_pb(material: Steel) -> model_pb2.SteelData:
    return _material_to_pb(material, model_pb2.SteelData(), _STEEL)


@pb_deserializer(model_pb2.SteelData)
def steel_from_pb(proto_data: model_pb2.SteelData) -> Steel:
    return _material_from_pb(Steel, proto_data, _STEEL)


@pb_serializer(Concrete)
def concrete_to_pb(material: Concrete) -> model_pb2.ConcreteData:
    return _material_to_pb(material, model_pb2.ConcreteData(), _CONCRETE)


@pb_deserializer(model_pb2.ConcreteData)
def concrete_from_pb(proto_data: model_pb2.ConcreteData) -> Concrete:
    return _material_from_pb(Concrete, proto_data, _CONCRETE)


# =============================================================================
# Interactions
# =============================================================================


def _fill_record(proto_data, record):
    _fill_identity(proto_data, record)
    data = record.__data__
    proto_data.element_a = data["element_a"]
    proto_data.element_b = data["element_b"]
    return data


def _record_data(proto_data):
    return {"element_a": proto_data.element_a, "element_b": proto_data.element_b, "name": _optional(proto_data, "name")}


@pb_serializer(InteractionRecord)
def interaction_record_to_pb(record: InteractionRecord) -> model_pb2.InteractionRecordData:
    proto_data = model_pb2.InteractionRecordData()
    _fill_record(proto_data, record)
    return proto_data


@pb_deserializer(model_pb2.InteractionRecordData)
def interaction_record_from_pb(proto_data: model_pb2.InteractionRecordData) -> InteractionRecord:
    return _restore_identity(InteractionRecord.__from_data__(_record_data(proto_data)), proto_data)


@pb_serializer(ContactRecord)
def contact_record_to_pb(record: ContactRecord) -> model_pb2.ContactRecordData:
    proto_data = model_pb2.ContactRecordData()
    data = _fill_record(proto_data, record)
    proto_data.contacts.extend(contact_to_pb(contact) for contact in data["contacts"])
    return proto_data


@pb_deserializer(model_pb2.ContactRecordData)
def contact_record_from_pb(proto_data: model_pb2.ContactRecordData) -> ContactRecord:
    data = _record_data(proto_data)
    data["contacts"] = [contact_from_pb(contact) for contact in proto_data.contacts]
    return _restore_identity(ContactRecord.__from_data__(data), proto_data)


@pb_serializer(ModifierRecord)
def modifier_record_to_pb(record: ModifierRecord) -> model_pb2.ModifierRecordData:
    proto_data = model_pb2.ModifierRecordData()
    data = _fill_record(proto_data, record)
    proto_data.modifier.CopyFrom(_serializer_any(data["modifier"]))
    proto_data.order = data["order"]
    return proto_data


@pb_deserializer(model_pb2.ModifierRecordData)
def modifier_record_from_pb(proto_data: model_pb2.ModifierRecordData) -> ModifierRecord:
    data = _record_data(proto_data)
    data["modifier"] = _deserialize_any(proto_data.modifier)
    data["order"] = proto_data.order
    return _restore_identity(ModifierRecord.__from_data__(data), proto_data)


@pb_serializer(Contact)
def contact_to_pb(contact: Contact) -> model_pb2.ContactData:
    proto_data = model_pb2.ContactData()
    _fill_identity(proto_data, contact)
    proto_data.region.CopyFrom(planar_region_to_pb(contact.region))
    return proto_data


@pb_deserializer(model_pb2.ContactData)
def contact_from_pb(proto_data: model_pb2.ContactData) -> Contact:
    data = {"name": _optional(proto_data, "name"), "region": planar_region_from_pb(proto_data.region)}
    return _restore_identity(Contact.__from_data__(data), proto_data)


@pb_serializer(PlanarRegion)
def planar_region_to_pb(region: PlanarRegion) -> model_pb2.PlanarRegionData:
    proto_data = model_pb2.PlanarRegionData()
    _fill_identity(proto_data, region)
    data = region.__data__
    proto_data.exterior.CopyFrom(polygon_to_pb(data["exterior"]))
    proto_data.holes.extend(polygon_to_pb(hole) for hole in data["holes"])
    proto_data.frame.CopyFrom(frame_to_pb(data["frame"]))
    return proto_data


@pb_deserializer(model_pb2.PlanarRegionData)
def planar_region_from_pb(proto_data: model_pb2.PlanarRegionData) -> PlanarRegion:
    data = {
        "exterior": polygon_from_pb(proto_data.exterior),
        "holes": [polygon_from_pb(hole) for hole in proto_data.holes],
        "frame": frame_from_pb(proto_data.frame),
        "name": _optional(proto_data, "name"),
    }
    return _restore_identity(PlanarRegion.__from_data__(data), proto_data)


# =============================================================================
# Modifiers
# =============================================================================


@pb_serializer(Modifier)
def modifier_to_pb(modifier: Modifier) -> model_pb2.ModifierData:
    proto_data = model_pb2.ModifierData()
    _fill_identity(proto_data, modifier)
    return proto_data


@pb_deserializer(model_pb2.ModifierData)
def modifier_from_pb(proto_data: model_pb2.ModifierData) -> Modifier:
    return _restore_identity(Modifier(), proto_data)


@pb_serializer(BrepDifferenceModifier)
def brep_difference_modifier_to_pb(modifier: BrepDifferenceModifier) -> model_pb2.BrepDifferenceModifierData:
    proto_data = model_pb2.BrepDifferenceModifierData()
    _fill_identity(proto_data, modifier)
    return proto_data


@pb_deserializer(model_pb2.BrepDifferenceModifierData)
def brep_difference_modifier_from_pb(proto_data: model_pb2.BrepDifferenceModifierData) -> BrepDifferenceModifier:
    return _restore_identity(BrepDifferenceModifier(), proto_data)
