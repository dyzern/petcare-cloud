from __future__ import annotations

from abc import ABC, abstractmethod
import os
import uuid

from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename


class PhotoStorageService(ABC):
    @abstractmethod
    def save_animal_photo(self, animal_id: str, file_storage: FileStorage) -> str:
        raise NotImplementedError

    @abstractmethod
    def save_animal_document(self, animal_id: str, file_storage: FileStorage) -> str:
        raise NotImplementedError


class LocalPhotoStorageService(PhotoStorageService):
    allowed_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    allowed_doc_extensions = {".pdf", ".doc", ".docx", ".txt", ".csv", ".xlsx"}

    def __init__(self, upload_dir: str, url_prefix: str) -> None:
        self.upload_dir = upload_dir
        self.url_prefix = url_prefix.rstrip("/")
        os.makedirs(self.upload_dir, exist_ok=True)

    def save_animal_photo(self, animal_id: str, file_storage: FileStorage) -> str:
        original_name = secure_filename(file_storage.filename or "")
        extension = os.path.splitext(original_name)[1].lower() or ".jpg"

        if extension not in self.allowed_extensions:
            raise ValueError("Formato de foto nao suportado.")

        filename = f"{animal_id}-{uuid.uuid4().hex}{extension}"
        filepath = os.path.join(self.upload_dir, filename)
        file_storage.save(filepath)
        return f"{self.url_prefix}/{filename}"

    def save_animal_document(self, animal_id: str, file_storage: FileStorage) -> str:
        original_name = secure_filename(file_storage.filename or "")
        extension = os.path.splitext(original_name)[1].lower() or ".pdf"
        if extension not in self.allowed_doc_extensions:
            raise ValueError("Formato de documento não suportado.")
        filename = f"{animal_id}-{uuid.uuid4().hex}{extension}"
        filepath = os.path.join(self.upload_dir, filename)
        file_storage.save(filepath)
        return f"{self.url_prefix}/{filename}"


class BlobStorageService(PhotoStorageService):
    allowed_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
    allowed_doc_extensions = {".pdf", ".doc", ".docx", ".txt", ".csv", ".xlsx"}

    def __init__(
        self,
        account_url: str,
        container_name: str,
        connection_string: str | None = None,
    ) -> None:
        from azure.storage.blob import BlobServiceClient

        if connection_string:
            self._client = BlobServiceClient.from_connection_string(connection_string)
        else:
            from azure.identity import DefaultAzureCredential
            self._client = BlobServiceClient(account_url=account_url, credential=DefaultAzureCredential())

        self._container = container_name
        self._doc_container = container_name.replace("photos", "documents")
        try:
            self._client.get_container_client(container_name).create_container()
        except Exception:
            pass
        try:
            self._client.get_container_client(self._doc_container).create_container()
        except Exception:
            pass

    def save_animal_photo(self, animal_id: str, file_storage: FileStorage) -> str:
        original_name = secure_filename(file_storage.filename or "")
        extension = os.path.splitext(original_name)[1].lower() or ".jpg"

        if extension not in self.allowed_extensions:
            raise ValueError("Formato de foto nao suportado.")

        blob_name = f"{animal_id}/{uuid.uuid4().hex}{extension}"
        container_client = self._client.get_container_client(self._container)
        blob_client = container_client.get_blob_client(blob_name)
        blob_client.upload_blob(file_storage.stream, overwrite=True)
        return blob_client.url

    def save_animal_document(self, animal_id: str, file_storage: FileStorage) -> str:
        original_name = secure_filename(file_storage.filename or "")
        extension = os.path.splitext(original_name)[1].lower() or ".pdf"
        if extension not in self.allowed_doc_extensions:
            raise ValueError("Formato de documento não suportado.")
        blob_name = f"{animal_id}/{uuid.uuid4().hex}{extension}"
        container_client = self._client.get_container_client(self._doc_container)
        blob_client = container_client.get_blob_client(blob_name)
        blob_client.upload_blob(file_storage.stream, overwrite=True)
        return blob_client.url


def get_photo_storage_service(
    provider: str,
    upload_dir: str,
    url_prefix: str,
    blob_account_url: str | None = None,
    blob_container: str = "animal-photos",
    blob_connection_string: str | None = None,
) -> PhotoStorageService:
    if provider == "blob":
        if not blob_account_url and not blob_connection_string:
            raise ValueError(
                "BLOB_ACCOUNT_URL ou BLOB_CONNECTION_STRING necessario quando PHOTO_STORAGE_PROVIDER=blob"
            )
        return BlobStorageService(
            account_url=blob_account_url or "",
            container_name=blob_container,
            connection_string=blob_connection_string,
        )
    return LocalPhotoStorageService(upload_dir=upload_dir, url_prefix=url_prefix)
