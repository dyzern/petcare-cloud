from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


def _strip_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


class AdoptionStatus(str, Enum):
    AVAILABLE = "available"
    IN_TREATMENT = "in_treatment"
    ADOPTED = "adopted"
    RESERVED = "reserved"


class LocationType(str, Enum):
    ADOPTION_CENTER = "adoption_center"
    TEMPORARY_HOME = "temporary_home"
    VET_CLINIC = "vet_clinic"


class MedicalRecord(BaseModel):
    id: str = Field(..., description="Identificador unico do registo medico")
    date: datetime = Field(default_factory=datetime.utcnow)
    description: str
    veterinarian: Optional[str] = None
    documents: list[str] = Field(
        default_factory=list,
        description="Lista de URLs ou ids de documentos no Blob Storage",
    )

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("A descricao do registo medico e obrigatoria.")
        return cleaned

    @field_validator("veterinarian")
    @classmethod
    def normalize_veterinarian(cls, value: Optional[str]) -> Optional[str]:
        return _strip_text(value)


class AnimalBase(BaseModel):
    name: str
    species: str
    breed: Optional[str] = None
    age_years: Optional[float] = None
    microchip_number: Optional[str] = None
    responsible_vet: Optional[str] = None
    adoption_status: AdoptionStatus = AdoptionStatus.AVAILABLE
    location_type: LocationType
    location_description: Optional[str] = None

    @field_validator("name", "species")
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo e obrigatorio.")
        return cleaned

    @field_validator(
        "breed",
        "microchip_number",
        "responsible_vet",
        "location_description",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value: Optional[str]) -> Optional[str]:
        return _strip_text(value)

    @field_validator("age_years")
    @classmethod
    def validate_age(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and value < 0:
            raise ValueError("A idade nao pode ser negativa.")
        return value


class AnimalCreate(AnimalBase):
    pass


class AnimalUpdate(BaseModel):
    name: Optional[str] = None
    species: Optional[str] = None
    breed: Optional[str] = None
    age_years: Optional[float] = None
    microchip_number: Optional[str] = None
    responsible_vet: Optional[str] = None
    adoption_status: Optional[AdoptionStatus] = None
    location_type: Optional[LocationType] = None
    location_description: Optional[str] = None
    photo_urls: Optional[list[str]] = None
    document_urls: Optional[list[str]] = None

    @field_validator("name", "species")
    @classmethod
    def validate_optional_required_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Este campo nao pode ficar vazio.")
        return cleaned

    @field_validator(
        "breed",
        "microchip_number",
        "responsible_vet",
        "location_description",
        mode="before",
    )
    @classmethod
    def normalize_optional_update_text(cls, value: Optional[str]) -> Optional[str]:
        return _strip_text(value)

    @field_validator("age_years")
    @classmethod
    def validate_optional_age(cls, value: Optional[float]) -> Optional[float]:
        if value is not None and value < 0:
            raise ValueError("A idade nao pode ser negativa.")
        return value


class Animal(AnimalBase):
    id: str
    created_at: datetime
    updated_at: datetime
    medical_history: list[MedicalRecord] = Field(default_factory=list)
    photo_urls: list[str] = Field(default_factory=list)
    document_urls: list[str] = Field(default_factory=list)


class VeterinarianBase(BaseModel):
    name: str
    birth_date: Optional[str] = None
    license_no: Optional[str] = None
    specialty: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("O nome do veterinario e obrigatorio.")
        return cleaned

    @field_validator(
        "birth_date",
        "license_no",
        "specialty",
        "phone",
        "email",
        mode="before",
    )
    @classmethod
    def normalize_optional_fields(cls, value: Optional[str]) -> Optional[str]:
        return _strip_text(value)


class VeterinarianCreate(VeterinarianBase):
    pass


class Veterinarian(VeterinarianBase):
    id: str
    created_at: datetime


class UserCreate(BaseModel):
    name: str
    email: str
    password_hash: str
    role: str = "user"

    @field_validator("name")
    @classmethod
    def validate_user_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("O nome e obrigatorio.")
        return cleaned

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        cleaned = value.strip().lower()
        if not cleaned or "@" not in cleaned:
            raise ValueError("Indica um email valido.")
        return cleaned


class User(BaseModel):
    id: str
    name: str
    email: str
    password_hash: str
    created_at: datetime
    role: str = "user"
