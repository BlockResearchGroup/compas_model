"""Authored element metadata and validation results."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jsonschema.protocols import Validator

type MetadataValue = None | bool | int | float | str | list[MetadataValue] | dict[str, MetadataValue]
type Metadata = dict[str, MetadataValue]
type MetadataPath = tuple[str | int, ...]


@dataclass(frozen=True)
class MetadataIssue:
    """Describe a failed metadata constraint on an element.

    The path is relative to that element's metadata object. An empty path
    refers to the whole object. Missing properties are reported at their
    containing object.

    """

    element_guid: str
    path: MetadataPath
    message: str


def _copy_metadata(values: Mapping[str, MetadataValue]) -> Metadata:
    """Copy JSON object data into storage owned by the recipient."""
    if not isinstance(values, Mapping):
        raise TypeError("Metadata must be a mapping.")
    if any(not isinstance(key, str) for key in values):
        raise TypeError("Metadata keys must be strings.")
    try:
        return {key: _copy_value(value) for key, value in values.items()}
    except RecursionError as error:
        raise ValueError("Metadata must be an acyclic JSON object with finite nesting.") from error


def _copy_value(value: MetadataValue) -> MetadataValue:
    if isinstance(value, dict):
        return _copy_metadata(value)
    if isinstance(value, list):
        return [_copy_value(item) for item in value]
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("Metadata numbers must be finite.")
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError("Metadata values must be JSON values.")


def _checked_schema(schema: Mapping[str, MetadataValue]) -> Metadata:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    owned = _copy_metadata(schema)
    try:
        Draft202012Validator.check_schema(owned)
    except SchemaError as error:
        raise ValueError(f"Invalid metadata schema at {error.json_path}: {error.message}") from error
    return owned


def _validator(schema: Metadata) -> "Validator":
    from jsonschema import Draft202012Validator
    from referencing import Registry

    # Resolve bundled and local references without retrieving external documents.
    return Draft202012Validator(schema, registry=Registry())


def _validation_issues(validator: "Validator", element_guid: str, values: Metadata) -> list[MetadataIssue]:
    from referencing.exceptions import Unresolvable

    issues: list[MetadataIssue] = []
    try:
        for error in validator.iter_errors(values):
            issues.append(MetadataIssue(element_guid, tuple(error.absolute_path), error.message))
    except Unresolvable as error:
        issues.append(MetadataIssue(element_guid, (), f"Unresolved metadata schema reference: {error.ref}"))
    return issues
