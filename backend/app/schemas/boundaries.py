from typing import Any, Literal

from pydantic import BaseModel


class ProvinceProperties(BaseModel):
    province: str


class LocationAddress(BaseModel):
    longitude: float
    latitude: float
    province: str | None
    district: str | None


class ProvinceFeature(BaseModel):
    type: Literal["Feature"]
    id: str
    geometry: dict[str, Any]
    properties: ProvinceProperties


class ProvinceFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[ProvinceFeature]


class LithologyFeature(BaseModel):
    type: Literal["Feature"]
    id: str
    geometry: dict[str, Any]
    properties: dict[str, str | int | None]


class LithologyFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[LithologyFeature]
