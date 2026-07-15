from datetime import datetime

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError

from ..auth import admin_required, login_required
from ..models import AnimalCreate, AnimalUpdate, MedicalRecord


animals_bp = Blueprint("animals", __name__)


def _repo():
    return current_app.extensions["animal_repository"]


@animals_bp.get("/")
@login_required
def list_animals():
    animals = _repo().list_animals()
    return jsonify([animal.model_dump(mode="json") for animal in animals]), 200


@animals_bp.post("/")
@admin_required
def create_animal():
    body = request.get_json(silent=True) or {}

    try:
        data = AnimalCreate(**body)
    except ValidationError as exc:
        return jsonify({"error": "Invalid data", "details": exc.errors()}), 400

    animal = _repo().create_animal(data)
    return jsonify(animal.model_dump(mode="json")), 201


@animals_bp.get("/<animal_id>")
@login_required
def get_animal(animal_id: str):
    animal = _repo().get_animal(animal_id)
    if not animal:
        return jsonify({"error": "Animal not found"}), 404
    return jsonify(animal.model_dump(mode="json")), 200


@animals_bp.patch("/<animal_id>")
@admin_required
def update_animal(animal_id: str):
    body = request.get_json(silent=True) or {}

    try:
        data = AnimalUpdate(**body)
    except ValidationError as exc:
        return jsonify({"error": "Invalid data", "details": exc.errors()}), 400

    animal = _repo().update_animal(animal_id, data)
    if not animal:
        return jsonify({"error": "Animal not found"}), 404
    return jsonify(animal.model_dump(mode="json")), 200


@animals_bp.delete("/<animal_id>")
@admin_required
def delete_animal(animal_id: str):
    deleted = _repo().delete_animal(animal_id)
    if not deleted:
        return jsonify({"error": "Animal not found"}), 404
    return "", 204


@animals_bp.post("/<animal_id>/medical-records")
@admin_required
def add_medical_record(animal_id: str):
    body = request.get_json(silent=True) or {}

    try:
        record = MedicalRecord(
            id=body.get("id") or f"mr-{int(datetime.utcnow().timestamp())}",
            date=body.get("date", datetime.utcnow()),
            description=body["description"],
            veterinarian=body.get("veterinarian"),
            documents=body.get("documents", []),
        )
    except KeyError:
        return jsonify({"error": "Field 'description' is required"}), 400
    except ValidationError as exc:
        return jsonify({"error": "Invalid data", "details": exc.errors()}), 400

    animal = _repo().add_medical_record(animal_id, record)
    if not animal:
        return jsonify({"error": "Animal not found"}), 404
    return jsonify(animal.model_dump(mode="json")), 201
