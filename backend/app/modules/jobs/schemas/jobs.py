
from datetime import date, datetime
from urllib.parse import urlsplit

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


def normalize_required_text(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()
    if not value:
        raise ValueError("This field cannot be empty.")

    return value


def normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()
    return value or None


def validate_source_url(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()
    if not value:
        return None

    if len(value) > 500:
        raise ValueError("Source URL cannot exceed 500 characters.")

    parsed = urlsplit(value)

    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or not parsed.hostname
    ):
        raise ValueError("Source URL must be a valid HTTP or HTTPS URL.")

    return value


class JobOfferCreate(BaseModel):
    country: str = Field(min_length=1, max_length=100)
    job_title: str = Field(min_length=1, max_length=255)
    salary: str = Field(min_length=1, max_length=100)
    requirements: str | None = None
    vacancies: int | None = Field(default=None, gt=0)
    application_deadline: date | None = None
    source_url: str | None = None

    _normalize_country = field_validator("country")(normalize_required_text)
    _normalize_title = field_validator("job_title")(normalize_required_text)
    _normalize_salary = field_validator("salary")(normalize_required_text)
    _normalize_requirements = field_validator("requirements")(
        normalize_optional_text
    )
    _validate_url = field_validator("source_url")(validate_source_url)


class JobOfferUpdate(BaseModel):
    country: str | None = Field(default=None, min_length=1, max_length=100)
    job_title: str | None = Field(default=None, min_length=1, max_length=255)
    salary: str | None = Field(default=None, min_length=1, max_length=100)
    requirements: str | None = None
    vacancies: int | None = Field(default=None, gt=0)
    application_deadline: date | None = None
    source_url: str | None = None

    _normalize_country = field_validator("country")(normalize_required_text)
    _normalize_title = field_validator("job_title")(normalize_required_text)
    _normalize_salary = field_validator("salary")(normalize_required_text)
    _normalize_requirements = field_validator("requirements")(
        normalize_optional_text
    )
    _validate_url = field_validator("source_url")(validate_source_url)

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        required_fields = {"country", "job_title", "salary"}

        for field in required_fields & self.model_fields_set:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null.")

        return self


class JobOfferResponse(BaseModel):
    id: int
    country: str
    job_title: str
    salary: str
    requirements: str | None
    vacancies: int | None
    application_deadline: date | None
    source_url: str | None
    status: str
    last_verified_at: datetime | None
    managed_by: int

    model_config = ConfigDict(from_attributes=True)
