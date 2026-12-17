from compas_pb.generated import datastructures_pb2 as _datastructures_pb2
from compas_pb.generated import geometry_pb2 as _geometry_pb2
from compas_pb.generated import message_pb2 as _message_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ModelData(_message.Message):
    __slots__ = ("guid", "name", "unit", "transformation", "elements", "materials", "collections", "interactions", "hierarchy")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    UNIT_FIELD_NUMBER: _ClassVar[int]
    TRANSFORMATION_FIELD_NUMBER: _ClassVar[int]
    ELEMENTS_FIELD_NUMBER: _ClassVar[int]
    MATERIALS_FIELD_NUMBER: _ClassVar[int]
    COLLECTIONS_FIELD_NUMBER: _ClassVar[int]
    INTERACTIONS_FIELD_NUMBER: _ClassVar[int]
    HIERARCHY_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    unit: str
    transformation: _message_pb2.AnyData
    elements: _containers.RepeatedCompositeFieldContainer[_message_pb2.AnyData]
    materials: _containers.RepeatedCompositeFieldContainer[_message_pb2.AnyData]
    collections: _containers.RepeatedCompositeFieldContainer[CollectionData]
    interactions: _containers.RepeatedCompositeFieldContainer[_message_pb2.AnyData]
    hierarchy: _containers.RepeatedCompositeFieldContainer[HierarchyEntryData]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., unit: _Optional[str] = ..., transformation: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ..., elements: _Optional[_Iterable[_Union[_message_pb2.AnyData, _Mapping]]] = ..., materials: _Optional[_Iterable[_Union[_message_pb2.AnyData, _Mapping]]] = ..., collections: _Optional[_Iterable[_Union[CollectionData, _Mapping]]] = ..., interactions: _Optional[_Iterable[_Union[_message_pb2.AnyData, _Mapping]]] = ..., hierarchy: _Optional[_Iterable[_Union[HierarchyEntryData, _Mapping]]] = ...) -> None: ...

class HierarchyEntryData(_message.Message):
    __slots__ = ("element", "parent", "name", "attributes")
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _message_pb2.AnyData
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ...) -> None: ...
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    PARENT_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    element: str
    parent: str
    name: str
    attributes: _containers.MessageMap[str, _message_pb2.AnyData]
    def __init__(self, element: _Optional[str] = ..., parent: _Optional[str] = ..., name: _Optional[str] = ..., attributes: _Optional[_Mapping[str, _message_pb2.AnyData]] = ...) -> None: ...

class CollectionData(_message.Message):
    __slots__ = ("guid", "name", "element_guids", "attributes")
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _message_pb2.AnyData
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ...) -> None: ...
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_GUIDS_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    element_guids: _containers.RepeatedScalarFieldContainer[str]
    attributes: _containers.MessageMap[str, _message_pb2.AnyData]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., element_guids: _Optional[_Iterable[str]] = ..., attributes: _Optional[_Mapping[str, _message_pb2.AnyData]] = ...) -> None: ...

class ElementData(_message.Message):
    __slots__ = ("guid", "name", "transformation", "features", "material")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    TRANSFORMATION_FIELD_NUMBER: _ClassVar[int]
    FEATURES_FIELD_NUMBER: _ClassVar[int]
    MATERIAL_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    transformation: _message_pb2.AnyData
    features: _containers.RepeatedCompositeFieldContainer[_message_pb2.AnyData]
    material: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., transformation: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ..., features: _Optional[_Iterable[_Union[_message_pb2.AnyData, _Mapping]]] = ..., material: _Optional[str] = ...) -> None: ...

class GroupData(_message.Message):
    __slots__ = ("element",)
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    element: ElementData
    def __init__(self, element: _Optional[_Union[ElementData, _Mapping]] = ...) -> None: ...

class MeshElementData(_message.Message):
    __slots__ = ("element", "geometry")
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    GEOMETRY_FIELD_NUMBER: _ClassVar[int]
    element: ElementData
    geometry: _datastructures_pb2.MeshData
    def __init__(self, element: _Optional[_Union[ElementData, _Mapping]] = ..., geometry: _Optional[_Union[_datastructures_pb2.MeshData, _Mapping]] = ...) -> None: ...

class BrepElementData(_message.Message):
    __slots__ = ("element", "geometry")
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    GEOMETRY_FIELD_NUMBER: _ClassVar[int]
    element: ElementData
    geometry: _message_pb2.AnyData
    def __init__(self, element: _Optional[_Union[ElementData, _Mapping]] = ..., geometry: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ...) -> None: ...

class PrimitiveElementData(_message.Message):
    __slots__ = ("element", "primitive")
    ELEMENT_FIELD_NUMBER: _ClassVar[int]
    PRIMITIVE_FIELD_NUMBER: _ClassVar[int]
    element: ElementData
    primitive: _message_pb2.AnyData
    def __init__(self, element: _Optional[_Union[ElementData, _Mapping]] = ..., primitive: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ...) -> None: ...

class FeatureData(_message.Message):
    __slots__ = ("guid", "name")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class MaterialData(_message.Message):
    __slots__ = ("guid", "name")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class TimberData(_message.Message):
    __slots__ = ("guid", "name")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class SteelData(_message.Message):
    __slots__ = ("guid", "name", "fy", "fu")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    FY_FIELD_NUMBER: _ClassVar[int]
    FU_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    fy: float
    fu: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., fy: _Optional[float] = ..., fu: _Optional[float] = ...) -> None: ...

class ConcreteData(_message.Message):
    __slots__ = ("guid", "name", "fck", "fck_cube", "fcm", "fctm", "Ecm", "density", "poisson")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    FCK_FIELD_NUMBER: _ClassVar[int]
    FCK_CUBE_FIELD_NUMBER: _ClassVar[int]
    FCM_FIELD_NUMBER: _ClassVar[int]
    FCTM_FIELD_NUMBER: _ClassVar[int]
    ECM_FIELD_NUMBER: _ClassVar[int]
    DENSITY_FIELD_NUMBER: _ClassVar[int]
    POISSON_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    fck: float
    fck_cube: float
    fcm: float
    fctm: float
    Ecm: float
    density: float
    poisson: float
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., fck: _Optional[float] = ..., fck_cube: _Optional[float] = ..., fcm: _Optional[float] = ..., fctm: _Optional[float] = ..., Ecm: _Optional[float] = ..., density: _Optional[float] = ..., poisson: _Optional[float] = ...) -> None: ...

class InteractionRecordData(_message.Message):
    __slots__ = ("guid", "name", "element_a", "element_b")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_A_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_B_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    element_a: str
    element_b: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., element_a: _Optional[str] = ..., element_b: _Optional[str] = ...) -> None: ...

class ContactRecordData(_message.Message):
    __slots__ = ("guid", "name", "element_a", "element_b", "contacts")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_A_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_B_FIELD_NUMBER: _ClassVar[int]
    CONTACTS_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    element_a: str
    element_b: str
    contacts: _containers.RepeatedCompositeFieldContainer[ContactData]
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., element_a: _Optional[str] = ..., element_b: _Optional[str] = ..., contacts: _Optional[_Iterable[_Union[ContactData, _Mapping]]] = ...) -> None: ...

class ModifierRecordData(_message.Message):
    __slots__ = ("guid", "name", "element_a", "element_b", "modifier", "order")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_A_FIELD_NUMBER: _ClassVar[int]
    ELEMENT_B_FIELD_NUMBER: _ClassVar[int]
    MODIFIER_FIELD_NUMBER: _ClassVar[int]
    ORDER_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    element_a: str
    element_b: str
    modifier: _message_pb2.AnyData
    order: int
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., element_a: _Optional[str] = ..., element_b: _Optional[str] = ..., modifier: _Optional[_Union[_message_pb2.AnyData, _Mapping]] = ..., order: _Optional[int] = ...) -> None: ...

class ContactData(_message.Message):
    __slots__ = ("guid", "name", "region")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    region: PlanarRegionData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., region: _Optional[_Union[PlanarRegionData, _Mapping]] = ...) -> None: ...

class PlanarRegionData(_message.Message):
    __slots__ = ("guid", "name", "exterior", "holes", "frame")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    EXTERIOR_FIELD_NUMBER: _ClassVar[int]
    HOLES_FIELD_NUMBER: _ClassVar[int]
    FRAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    exterior: _geometry_pb2.PolygonData
    holes: _containers.RepeatedCompositeFieldContainer[_geometry_pb2.PolygonData]
    frame: _geometry_pb2.FrameData
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ..., exterior: _Optional[_Union[_geometry_pb2.PolygonData, _Mapping]] = ..., holes: _Optional[_Iterable[_Union[_geometry_pb2.PolygonData, _Mapping]]] = ..., frame: _Optional[_Union[_geometry_pb2.FrameData, _Mapping]] = ...) -> None: ...

class ModifierData(_message.Message):
    __slots__ = ("guid", "name")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class BrepDifferenceModifierData(_message.Message):
    __slots__ = ("guid", "name")
    GUID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    guid: str
    name: str
    def __init__(self, guid: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...
