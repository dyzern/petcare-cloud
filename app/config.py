import os
import secrets

from dotenv import load_dotenv
from flask import Flask


class Settings:
    COSMOSDB_URL: str | None
    COSMOSDB_KEY: str | None
    COSMOSDB_DATABASE: str | None
    COSMOSDB_CONTAINER_ANIMALS: str | None
    COSMOSDB_CONTAINER_VETS: str | None
    COSMOSDB_CONTAINER_USERS: str | None
    BLOB_ACCOUNT_URL: str | None
    BLOB_CONNECTION_STRING: str | None
    BLOB_CONTAINER_PHOTOS: str | None
    BLOB_CONTAINER_DOCUMENTS: str | None
    FUNCTION_RELATORIO_URL: str | None
    FUNCTION_RELATORIO_KEY: str | None
    SECRET_KEY: str | None
    ANIMAL_REPOSITORY_PROVIDER: str
    PHOTO_STORAGE_PROVIDER: str
    DATA_DIR: str
    ANIMALS_FILE: str
    VETS_FILE: str
    USERS_FILE: str
    LOCAL_PHOTOS_DIR: str
    LOCAL_PHOTOS_URL_PREFIX: str

    def __init__(self, app_root: str) -> None:
        self.COSMOSDB_URL = os.getenv("COSMOSDB_URL")
        self.COSMOSDB_KEY = os.getenv("COSMOSDB_KEY")
        self.COSMOSDB_DATABASE = os.getenv("COSMOSDB_DATABASE", "petcare-db")
        self.COSMOSDB_CONTAINER_ANIMALS = os.getenv(
            "COSMOSDB_CONTAINER_ANIMALS", "animals"
        )
        self.COSMOSDB_CONTAINER_VETS = os.getenv("COSMOSDB_CONTAINER_VETS", "vets")
        self.COSMOSDB_CONTAINER_USERS = os.getenv("COSMOSDB_CONTAINER_USERS", "users")

        self.BLOB_ACCOUNT_URL = os.getenv("BLOB_ACCOUNT_URL")
        self.BLOB_CONNECTION_STRING = os.getenv("BLOB_CONNECTION_STRING")
        self.BLOB_CONTAINER_PHOTOS = os.getenv(
            "BLOB_CONTAINER_PHOTOS", "animal-photos"
        )
        self.BLOB_CONTAINER_DOCUMENTS = os.getenv(
            "BLOB_CONTAINER_DOCUMENTS", "animal-documents"
        )
        self.FUNCTION_RELATORIO_URL = os.getenv("FUNCTION_RELATORIO_URL")
        self.FUNCTION_RELATORIO_KEY = os.getenv("FUNCTION_RELATORIO_KEY")

        self.SECRET_KEY = os.getenv("SECRET_KEY")
        self.ANIMAL_REPOSITORY_PROVIDER = os.getenv(
            "ANIMAL_REPOSITORY_PROVIDER", "json"
        ).lower()
        self.PHOTO_STORAGE_PROVIDER = os.getenv(
            "PHOTO_STORAGE_PROVIDER", "local"
        ).lower()

        self.DATA_DIR = os.path.join(app_root, "data")
        self.ANIMALS_FILE = os.getenv(
            "ANIMALS_FILE", os.path.join(self.DATA_DIR, "animals.json")
        )
        self.VETS_FILE = os.getenv(
            "VETS_FILE", os.path.join(self.DATA_DIR, "vets.json")
        )
        self.USERS_FILE = os.getenv(
            "USERS_FILE", os.path.join(self.DATA_DIR, "users.json")
        )
        self.LOCAL_PHOTOS_DIR = os.getenv(
            "LOCAL_PHOTOS_DIR", os.path.join(app_root, "static", "photos")
        )
        self.LOCAL_PHOTOS_URL_PREFIX = os.getenv(
            "LOCAL_PHOTOS_URL_PREFIX", "/static/photos"
        )


def load_config(app: Flask) -> None:
    load_dotenv()
    settings = Settings(app.root_path)

    app.config["SETTINGS"] = settings
    app.config["SECRET_KEY"] = settings.SECRET_KEY or secrets.token_hex(32)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["ANIMAL_REPOSITORY_PROVIDER"] = settings.ANIMAL_REPOSITORY_PROVIDER
    app.config["PHOTO_STORAGE_PROVIDER"] = settings.PHOTO_STORAGE_PROVIDER
    app.config["ANIMALS_FILE"] = settings.ANIMALS_FILE
    app.config["VETS_FILE"] = settings.VETS_FILE
    app.config["USERS_FILE"] = settings.USERS_FILE
    app.config["COSMOSDB_URL"] = settings.COSMOSDB_URL
    app.config["COSMOSDB_KEY"] = settings.COSMOSDB_KEY
    app.config["COSMOSDB_DATABASE"] = settings.COSMOSDB_DATABASE
    app.config["COSMOSDB_CONTAINER_ANIMALS"] = settings.COSMOSDB_CONTAINER_ANIMALS
    app.config["COSMOSDB_CONTAINER_VETS"] = settings.COSMOSDB_CONTAINER_VETS
    app.config["COSMOSDB_CONTAINER_USERS"] = settings.COSMOSDB_CONTAINER_USERS
    app.config["LOCAL_PHOTOS_DIR"] = settings.LOCAL_PHOTOS_DIR
    app.config["LOCAL_PHOTOS_URL_PREFIX"] = settings.LOCAL_PHOTOS_URL_PREFIX
    app.config["BLOB_ACCOUNT_URL"] = settings.BLOB_ACCOUNT_URL
    app.config["BLOB_CONNECTION_STRING"] = settings.BLOB_CONNECTION_STRING
    app.config["BLOB_CONTAINER_PHOTOS"] = settings.BLOB_CONTAINER_PHOTOS
    app.config["FUNCTION_RELATORIO_URL"] = settings.FUNCTION_RELATORIO_URL
    app.config["FUNCTION_RELATORIO_KEY"] = settings.FUNCTION_RELATORIO_KEY
