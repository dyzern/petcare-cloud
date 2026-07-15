from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
import json
import os
import uuid
from typing import Any, Optional

from azure.cosmos import CosmosClient
from azure.cosmos.exceptions import CosmosResourceNotFoundError

from .models import (
    Animal,
    AnimalCreate,
    AnimalUpdate,
    MedicalRecord,
    User,
    UserCreate,
    Veterinarian,
    VeterinarianCreate,
)


def _ensure_json_file(filepath: str, default_data: list[dict[str, Any]]) -> None:
    directory = os.path.dirname(filepath)
    if directory:
        os.makedirs(directory, exist_ok=True)
    if not os.path.exists(filepath):
        with open(filepath, "w", encoding="utf-8") as file:
            json.dump(default_data, file, ensure_ascii=False, indent=2)


def _read_json_file(filepath: str) -> list[dict[str, Any]]:
    _ensure_json_file(filepath, [])
    with open(filepath, "r", encoding="utf-8") as file:
        try:
            data = json.load(file)
        except json.JSONDecodeError:
            data = []
    return data if isinstance(data, list) else []


def _write_json_file(filepath: str, items: list[dict[str, Any]]) -> None:
    _ensure_json_file(filepath, [])
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(items, file, ensure_ascii=False, indent=2)


def _require_cosmos_settings(
    *,
    url: Optional[str],
    key: Optional[str],
    database: Optional[str],
    container: Optional[str],
) -> tuple[str, str, str, str]:
    if not url or not key or not database or not container:
        raise ValueError(
            "Configuracao Cosmos DB incompleta. Define COSMOSDB_URL, "
            "COSMOSDB_KEY, COSMOSDB_DATABASE e o nome do container."
        )
    return url, key, database, container


class CosmosRepositoryBase:
    def __init__(
        self,
        *,
        url: str,
        key: str,
        database: str,
        container: str,
    ) -> None:
        self.client = CosmosClient(url, credential=key)
        self.database = self.client.get_database_client(database)
        self.container = self.database.get_container_client(container)

    @staticmethod
    def _dump_document(model: Any) -> dict[str, Any]:
        return model.model_dump(mode="json")

    @staticmethod
    def _read_by_id(container: Any, item_id: str) -> Optional[dict[str, Any]]:
        try:
            return container.read_item(item=item_id, partition_key=item_id)
        except CosmosResourceNotFoundError:
            return None

    @staticmethod
    def _query_all(container: Any, query: str, parameters: Optional[list[dict[str, Any]]] = None) -> list[dict[str, Any]]:
        return list(
            container.query_items(
                query=query,
                parameters=parameters or [],
                enable_cross_partition_query=True,
            )
        )


class AnimalRepository(ABC):
    @abstractmethod
    def list_animals(self) -> list[Animal]:
        raise NotImplementedError

    @abstractmethod
    def get_animal(self, animal_id: str) -> Optional[Animal]:
        raise NotImplementedError

    @abstractmethod
    def create_animal(self, data: AnimalCreate) -> Animal:
        raise NotImplementedError

    @abstractmethod
    def update_animal(self, animal_id: str, data: AnimalUpdate) -> Optional[Animal]:
        raise NotImplementedError

    @abstractmethod
    def delete_animal(self, animal_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def add_medical_record(
        self, animal_id: str, record: MedicalRecord
    ) -> Optional[Animal]:
        raise NotImplementedError

    @abstractmethod
    def add_photo_url(self, animal_id: str, photo_url: str) -> Optional[Animal]:
        raise NotImplementedError

    def add_document_url(self, animal_id: str, document_url: str) -> Optional[Animal]:
        raise NotImplementedError


class JsonAnimalRepository(AnimalRepository):
    """
    Persistencia local em JSON com a mesma interface prevista para uma futura
    implementacao em CosmosDB.
    """

    def __init__(self, filepath: str) -> None:
        self.filepath = filepath
        _ensure_json_file(self.filepath, [])

    def _read_animals(self) -> list[Animal]:
        raw_items = _read_json_file(self.filepath)
        return [Animal(**item) for item in raw_items]

    def _write_animals(self, animals: list[Animal]) -> None:
        _write_json_file(
            self.filepath,
            [animal.model_dump(mode="json") for animal in animals],
        )

    def list_animals(self) -> list[Animal]:
        return self._read_animals()

    def get_animal(self, animal_id: str) -> Optional[Animal]:
        return next(
            (animal for animal in self._read_animals() if animal.id == animal_id),
            None,
        )

    def create_animal(self, data: AnimalCreate) -> Animal:
        animals = self._read_animals()
        now = datetime.utcnow()
        animal = Animal(
            id=str(uuid.uuid4()),
            created_at=now,
            updated_at=now,
            medical_history=[],
            photo_urls=[],
            document_urls=[],
            **data.model_dump(),
        )
        animals.append(animal)
        self._write_animals(animals)
        return animal

    def update_animal(self, animal_id: str, data: AnimalUpdate) -> Optional[Animal]:
        animals = self._read_animals()
        for index, animal in enumerate(animals):
            if animal.id != animal_id:
                continue

            updated = animal.model_copy(
                update={
                    **data.model_dump(exclude_unset=True),
                    "updated_at": datetime.utcnow(),
                }
            )
            animals[index] = updated
            self._write_animals(animals)
            return updated
        return None

    def delete_animal(self, animal_id: str) -> bool:
        animals = self._read_animals()
        remaining_animals = [animal for animal in animals if animal.id != animal_id]
        if len(remaining_animals) == len(animals):
            return False
        self._write_animals(remaining_animals)
        return True

    def add_medical_record(
        self, animal_id: str, record: MedicalRecord
    ) -> Optional[Animal]:
        animals = self._read_animals()
        for index, animal in enumerate(animals):
            if animal.id != animal_id:
                continue

            updated = animal.model_copy(
                update={
                    "medical_history": [*animal.medical_history, record],
                    "updated_at": datetime.utcnow(),
                }
            )
            animals[index] = updated
            self._write_animals(animals)
            return updated
        return None

    def add_photo_url(self, animal_id: str, photo_url: str) -> Optional[Animal]:
        animals = self._read_animals()
        for index, animal in enumerate(animals):
            if animal.id != animal_id:
                continue

            updated = animal.model_copy(
                update={
                    "photo_urls": [*animal.photo_urls, photo_url],
                    "updated_at": datetime.utcnow(),
                }
            )
            animals[index] = updated
            self._write_animals(animals)
            return updated
        return None

    def add_document_url(self, animal_id: str, document_url: str) -> Optional[Animal]:
        animals = self._read_animals()
        for index, animal in enumerate(animals):
            if animal.id != animal_id:
                continue
            updated = animal.model_copy(
                update={
                    "document_urls": [*(animal.document_urls or []), document_url],
                    "updated_at": datetime.utcnow(),
                }
            )
            animals[index] = updated
            self._write_animals(animals)
            return updated
        return None


class CosmosAnimalRepository(AnimalRepository):
    def __init__(
        self,
        *,
        url: str,
        key: str,
        database: str,
        container: str,
    ) -> None:
        self._base = CosmosRepositoryBase(
            url=url,
            key=key,
            database=database,
            container=container,
        )

    def list_animals(self) -> list[Animal]:
        items = self._base._query_all(
            self._base.container,
            "SELECT * FROM c ORDER BY c.created_at DESC",
        )
        return [Animal(**item) for item in items]

    def get_animal(self, animal_id: str) -> Optional[Animal]:
        item = self._base._read_by_id(self._base.container, animal_id)
        return Animal(**item) if item else None

    def create_animal(self, data: AnimalCreate) -> Animal:
        now = datetime.utcnow()
        animal = Animal(
            id=str(uuid.uuid4()),
            created_at=now,
            updated_at=now,
            medical_history=[],
            photo_urls=[],
            document_urls=[],
            **data.model_dump(),
        )
        self._base.container.create_item(self._base._dump_document(animal))
        return animal

    def update_animal(self, animal_id: str, data: AnimalUpdate) -> Optional[Animal]:
        current_item = self._base._read_by_id(self._base.container, animal_id)
        if not current_item:
            return None

        animal = Animal(**current_item).model_copy(
            update={
                **data.model_dump(exclude_unset=True),
                "updated_at": datetime.utcnow(),
            }
        )
        self._base.container.replace_item(
            item=animal_id,
            body=self._base._dump_document(animal),
        )
        return animal

    def delete_animal(self, animal_id: str) -> bool:
        current_item = self._base._read_by_id(self._base.container, animal_id)
        if not current_item:
            return False
        self._base.container.delete_item(item=animal_id, partition_key=animal_id)
        return True

    def add_medical_record(
        self, animal_id: str, record: MedicalRecord
    ) -> Optional[Animal]:
        current_item = self._base._read_by_id(self._base.container, animal_id)
        if not current_item:
            return None

        animal = Animal(**current_item).model_copy(
            update={
                "medical_history": [*Animal(**current_item).medical_history, record],
                "updated_at": datetime.utcnow(),
            }
        )
        self._base.container.replace_item(
            item=animal_id,
            body=self._base._dump_document(animal),
        )
        return animal

    def add_photo_url(self, animal_id: str, photo_url: str) -> Optional[Animal]:
        current_item = self._base._read_by_id(self._base.container, animal_id)
        if not current_item:
            return None

        current_animal = Animal(**current_item)
        animal = current_animal.model_copy(
            update={
                "photo_urls": [*current_animal.photo_urls, photo_url],
                "updated_at": datetime.utcnow(),
            }
        )
        self._base.container.replace_item(
            item=animal_id,
            body=self._base._dump_document(animal),
        )
        return animal

    def add_document_url(self, animal_id: str, document_url: str) -> Optional[Animal]:
        current_item = self._base._read_by_id(self._base.container, animal_id)
        if not current_item:
            return None
        current_animal = Animal(**current_item)
        animal = current_animal.model_copy(
            update={
                "document_urls": [*(current_animal.document_urls or []), document_url],
                "updated_at": datetime.utcnow(),
            }
        )
        self._base.container.replace_item(
            item=animal_id,
            body=self._base._dump_document(animal),
        )
        return animal


def get_animal_repository(
    filepath: Optional[str] = None,
    repository_type: str = "json",
    *,
    cosmos_url: Optional[str] = None,
    cosmos_key: Optional[str] = None,
    cosmos_database: Optional[str] = None,
    cosmos_container: Optional[str] = None,
) -> AnimalRepository:
    if repository_type == "cosmos":
        url, key, database, container = _require_cosmos_settings(
            url=cosmos_url,
            key=cosmos_key,
            database=cosmos_database,
            container=cosmos_container,
        )
        return CosmosAnimalRepository(
            url=url,
            key=key,
            database=database,
            container=container,
        )
    if not filepath:
        raise ValueError("JsonAnimalRepository precisa de um filepath.")
    return JsonAnimalRepository(filepath)


class VetRepository(ABC):
    @abstractmethod
    def list_vets(self) -> list[Veterinarian]:
        raise NotImplementedError

    @abstractmethod
    def create_vet(self, data: VeterinarianCreate) -> Veterinarian:
        raise NotImplementedError

    @abstractmethod
    def delete_vet(self, vet_id: str) -> bool:
        raise NotImplementedError


class JsonVetRepository(VetRepository):
    def __init__(self, filepath: str) -> None:
        self.filepath = filepath
        _ensure_json_file(self.filepath, [])

    def _read_vets(self) -> list[Veterinarian]:
        raw_items = _read_json_file(self.filepath)
        return [Veterinarian(**item) for item in raw_items]

    def _write_vets(self, vets: list[Veterinarian]) -> None:
        _write_json_file(
            self.filepath,
            [vet.model_dump(mode="json") for vet in vets],
        )

    def list_vets(self) -> list[Veterinarian]:
        return self._read_vets()

    def create_vet(self, data: VeterinarianCreate) -> Veterinarian:
        vets = self._read_vets()

        for existing_vet in vets:
            if existing_vet.name.lower() == data.name.lower():
                raise ValueError("Ja existe um veterinario com este nome.")

            if (
                data.license_no
                and existing_vet.license_no
                and existing_vet.license_no.lower() == data.license_no.lower()
            ):
                raise ValueError("Ja existe um veterinario com esta cedula.")

        vet = Veterinarian(
            id=str(uuid.uuid4()),
            created_at=datetime.utcnow(),
            **data.model_dump(),
        )
        vets.append(vet)
        self._write_vets(vets)
        return vet

    def delete_vet(self, vet_id: str) -> bool:
        vets = self._read_vets()
        remaining_vets = [vet for vet in vets if vet.id != vet_id]
        if len(remaining_vets) == len(vets):
            return False
        self._write_vets(remaining_vets)
        return True


class CosmosVetRepository(VetRepository):
    def __init__(
        self,
        *,
        url: str,
        key: str,
        database: str,
        container: str,
    ) -> None:
        self._base = CosmosRepositoryBase(
            url=url,
            key=key,
            database=database,
            container=container,
        )

    def list_vets(self) -> list[Veterinarian]:
        items = self._base._query_all(
            self._base.container,
            "SELECT * FROM c ORDER BY c.created_at DESC",
        )
        return [Veterinarian(**item) for item in items]

    def create_vet(self, data: VeterinarianCreate) -> Veterinarian:
        normalized_name = data.name.strip().lower()
        existing_vets = self.list_vets()

        for existing_vet in existing_vets:
            if existing_vet.name.lower() == normalized_name:
                raise ValueError("Ja existe um veterinario com este nome.")
            if (
                data.license_no
                and existing_vet.license_no
                and existing_vet.license_no.lower() == data.license_no.lower()
            ):
                raise ValueError("Ja existe um veterinario com esta cedula.")

        vet = Veterinarian(
            id=str(uuid.uuid4()),
            created_at=datetime.utcnow(),
            **data.model_dump(),
        )
        self._base.container.create_item(self._base._dump_document(vet))
        return vet

    def delete_vet(self, vet_id: str) -> bool:
        current_item = self._base._read_by_id(self._base.container, vet_id)
        if not current_item:
            return False
        self._base.container.delete_item(item=vet_id, partition_key=vet_id)
        return True


def get_vet_repository(
    filepath: str,
    repository_type: str = "json",
    *,
    cosmos_url: Optional[str] = None,
    cosmos_key: Optional[str] = None,
    cosmos_database: Optional[str] = None,
    cosmos_container: Optional[str] = None,
) -> VetRepository:
    if repository_type == "cosmos":
        url, key, database, container = _require_cosmos_settings(
            url=cosmos_url,
            key=cosmos_key,
            database=cosmos_database,
            container=cosmos_container,
        )
        return CosmosVetRepository(
            url=url,
            key=key,
            database=database,
            container=container,
        )
    return JsonVetRepository(filepath)


class UserRepository(ABC):
    @abstractmethod
    def create_user(self, data: UserCreate) -> User:
        raise NotImplementedError

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[User]:
        raise NotImplementedError


class JsonUserRepository(UserRepository):
    def __init__(self, filepath: str) -> None:
        self.filepath = filepath
        _ensure_json_file(self.filepath, [])

    def _read_users(self) -> list[User]:
        return [User(**item) for item in _read_json_file(self.filepath)]

    def _write_users(self, users: list[User]) -> None:
        _write_json_file(
            self.filepath,
            [user.model_dump(mode="json") for user in users],
        )

    def create_user(self, data: UserCreate) -> User:
        users = self._read_users()

        if any(user.email.lower() == data.email.lower() for user in users):
            raise ValueError("Ja existe uma conta com este email.")

        user = User(
            id=str(uuid.uuid4()),
            name=data.name,
            email=data.email,
            password_hash=data.password_hash,
            created_at=datetime.utcnow(),
        )
        users.append(user)
        self._write_users(users)
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        normalized_email = email.strip().lower()
        for user in self._read_users():
            if user.email.lower() == normalized_email:
                return user
        return None


class CosmosUserRepository(UserRepository):
    def __init__(
        self,
        *,
        url: str,
        key: str,
        database: str,
        container: str,
    ) -> None:
        self._base = CosmosRepositoryBase(
            url=url,
            key=key,
            database=database,
            container=container,
        )

    def create_user(self, data: UserCreate) -> User:
        if self.get_user_by_email(data.email):
            raise ValueError("Ja existe uma conta com este email.")

        user = User(
            id=str(uuid.uuid4()),
            name=data.name,
            email=data.email,
            password_hash=data.password_hash,
            created_at=datetime.utcnow(),
            role=data.role,
        )
        self._base.container.create_item(self._base._dump_document(user))
        return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        normalized_email = email.strip().lower()
        items = self._base._query_all(
            self._base.container,
            "SELECT * FROM c WHERE c.email = @email",
            parameters=[{"name": "@email", "value": normalized_email}],
        )
        if not items:
            return None
        return User(**items[0])


def get_user_repository(
    filepath: str,
    repository_type: str = "json",
    *,
    cosmos_url: Optional[str] = None,
    cosmos_key: Optional[str] = None,
    cosmos_database: Optional[str] = None,
    cosmos_container: Optional[str] = None,
) -> UserRepository:
    if repository_type == "cosmos":
        url, key, database, container = _require_cosmos_settings(
            url=cosmos_url,
            key=cosmos_key,
            database=cosmos_database,
            container=cosmos_container,
        )
        return CosmosUserRepository(
            url=url,
            key=key,
            database=database,
            container=container,
        )
    return JsonUserRepository(filepath)
