"""Readers for retired Model geometry formats."""

from typing import Any

from compas.geometry import PlanarRegion


class _PlanarRegionReader:
    """Decode the former Model region envelope directly into Core geometry."""

    @staticmethod
    def __jsonload__(data: dict[str, Any], guid: str | None = None, name: str | None = None) -> PlanarRegion:
        """Recover the geometry and keep its former frame for old contacts."""
        region = PlanarRegion.__jsonload__({"outer": data["exterior"], "holes": data["holes"]}, guid=guid, name=name or data.get("name"))
        setattr(region, "_legacy_contact_frame", data["frame"])
        return region
