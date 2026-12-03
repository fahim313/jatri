from datetime import date, datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

LicenseStatus = Literal[
    "Active",
    "Cancelled",
    "Expired",
    "Suspended",
]


def normalize_name(value: str) -> str:
    value = value.strip()

    if len(value) < 2:
        raise ValueError("Agency name must contain at least 2 characters.")

    return value


def normalize_rl_number(value: str) -> str:
    value = value.strip()

    if not value:
        raise ValueError("RL number cannot be empty.")

    return value


def normalize_license_status(value: str) -> str:
    value = value.strip().title()

    allowed_statuses = {
        "Active",
        "Cancelled",
        "Expired",
        "Suspended",
    }

    if value not in allowed_statuses:
        raise ValueError("Invalid license status.")

    return value


def validate_source_url(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    if len(value) > 500:
        raise ValueError("Source URL cannot exceed 500 characters.")

    parsed = urlsplit(value)

    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Source URL must be a valid HTTP or HTTPS URL.")

    return value


class AgencyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    rl_number: str = Field(min_length=1, max_length=50)
    license_status: LicenseStatus
    license_expiry: date | None = None
    source_url: str | None = None
    last_verified_at: datetime | None = None

    _normalize_name = field_validator("name")(normalize_name)
    _normalize_rl = field_validator("rl_number")(normalize_rl_number)
    _normalize_status = field_validator("license_status")(
        normalize_license_status
    )
    _validate_url = field_validator("source_url")(validate_source_url)


class AgencyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    rl_number: str | None = Field(default=None, min_length=1, max_length=50)
    license_status: LicenseStatus | None = None
    license_expiry: date | None = None
    source_url: str | None = None
    last_verified_at: datetime | None = None

    _normalize_name = field_validator("name")(normalize_name)
    _normalize_rl = field_validator("rl_number")(normalize_rl_number)
    _normalize_status = field_validator("license_status")(
        normalize_license_status
    )
    _validate_url = field_validator("source_url")(validate_source_url)

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        required_fields = {"name", "rl_number", "license_status"}

        for field in required_fields & self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")

        return self


class AgencyResponse(BaseModel):
    id: int
    name: str
    rl_number: str
    license_status: LicenseStatus
    license_expiry: date | None
    source_url: str | None
    last_verified_at: datetime | None
    managed_by: int

    model_config = ConfigDict(from_attributes=True)
