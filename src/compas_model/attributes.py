"""Authored element attributes and validation results."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import isfinite
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from jsonschema.protocols import Validator

type AttributeValue = None | bool | int | float | str | list[AttributeValue] | dict[str, AttributeValue]
type Attributes = dict[str, AttributeValue]
type AttributePath = tuple[str | int, ...]


@dataclass(frozen=True)
class AttributeIssue:
    """Describe a failed attribute constraint on an element.

    The path is relative to that element's attributes object. An empty path
    refers to the whole object. Missing properties are reported at their
    containing object.

    """

    element_guid: str
    path: AttributePath
    message: str


def _copy_attributes(values: Mapping[str, AttributeValue]) -> Attributes:
    """Copy JSON object data into storage owned by the recipient."""
    if not isinstance(values, Mapping):
        raise TypeError("Attributes must be a mapping.")
    if any(not isinstance(key, str) for key in values):
        raise TypeError("Attribute keys must be strings.")
    try:
        return {key: _copy_value(value) for key, value in values.items()}
    except RecursionError as error:
        raise ValueError("Attributes must be an acyclic JSON object with finite nesting.") from error


def _copy_value(value: AttributeValue) -> AttributeValue:
    if isinstance(value, dict):
        return _copy_attributes(value)
    if isinstance(value, list):
        return [_copy_value(item) for item in value]
    if isinstance(value, float) and not isfinite(value):
        raise ValueError("Attribute numbers must be finite.")
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError("Attribute values must be JSON values.")


def _checked_schema(schema: Mapping[str, AttributeValue]) -> Attributes:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError

    owned = _copy_attributes(schema)
    try:
        Draft202012Validator.check_schema(owned)
    except SchemaError as error:
        raise ValueError(f"Invalid attribute schema at {error.json_path}: {error.message}") from error
    return owned


def _validator(schema: Attributes) -> "Validator":
    from jsonschema import Draft202012Validator
    from referencing import Registry

    # Resolve bundled and local references without retrieving external documents.
    return Draft202012Validator(schema, registry=Registry())


def _validation_issues(validator: "Validator", element_guid: str, values: Attributes) -> list[AttributeIssue]:
    from referencing.exceptions import Unresolvable

    issues: list[AttributeIssue] = []
    try:
        for error in validator.iter_errors(values):
            issues.append(AttributeIssue(element_guid, tuple(error.absolute_path), error.message))
    except Unresolvable as error:
        issues.append(AttributeIssue(element_guid, (), f"Unresolved attribute schema reference: {error.ref}"))
    return issues
