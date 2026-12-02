"""
Cafe API Server
Provides a RESTful JSON interface for managing a database of cafes.

Endpoints
---------
GET    /cafes            List cafes (?location=..., ?random=true)
POST   /cafes            Create a cafe (supports Idempotency-Key UUID header)
GET    /cafes/<uuid>     Retrieve a single cafe
PATCH  /cafes/<uuid>     Partially update a cafe
DELETE /cafes/<uuid>     Delete a cafe (requires X-API-Key header)
"""

import os
import uuid
import secrets
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Boolean, String, Text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from utils import get_payload, parse_coffee_price, search_helper, to_bool

load_dotenv()

API_KEY = os.getenv("API_KEY")
if not API_KEY:
    raise RuntimeError("Missing API_KEY environment variable. Check your .env file.")

app = Flask(__name__)


# ==========================================
# DATABASE CONFIGURATION
# ==========================================
class Base(DeclarativeBase):
    pass


app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DB_URL")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 300}
db = SQLAlchemy(model_class=Base)
db.init_app(app)

# ==========================================
# MODELS
# ==========================================
class Cafe(db.Model):
    """Database model representing a cafe entity."""

    __tablename__ = "cafe"
    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(250), unique=True, nullable=False)
    map_url: Mapped[str] = mapped_column(Text, nullable=False)
    img_url: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[str] = mapped_column(String(250), nullable=False)
    seats: Mapped[str] = mapped_column(String(250), nullable=False)
    has_toilet: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_wifi: Mapped[bool] = mapped_column(Boolean, nullable=False)
    has_sockets: Mapped[bool] = mapped_column(Boolean, nullable=False)
    can_take_calls: Mapped[bool] = mapped_column(Boolean, nullable=False)
    coffee_price: Mapped[str | None] = mapped_column(String(250), nullable=True)

    def to_dict(self) -> dict:
        """Serialises the SQLAlchemy model instance into a Python dictionary."""
        return {column.name: getattr(self, column.name) for column in self.__table__.columns}


# ==========================================
# ROUTES
# ==========================================
@app.route("/")
def home():
    """Renders the API documentation landing page."""
    return render_template("index.html")


@app.route("/cafes", methods=["GET"])
def list_cafes():
    """
    Retrieves cafes.
    Optional query parameters:
      - location (str): partial/multi-word and typo-tolerant location filter
      - random (bool): return a single random cafe
    """
    query = db.select(Cafe)
    location_query = request.args.get("location", "").strip()
    matched_locations: list[str] = []
    exact_match = True

    if location_query:
        known_locations = db.session.scalars(db.select(Cafe.location).distinct()).all()
        matched_locations, exact_match = search_helper(location_query, known_locations)

        if not matched_locations:
            return jsonify(error={"Not found": "No cafes found at the specified location."}), 404

        query = query.where(Cafe.location.in_(matched_locations))

    want_random = "random" in request.args and to_bool(
        request.args.get("random") or "true"
    )
    if want_random:
        query = query.order_by(db.func.random()).limit(1)

    cafes = [cafe.to_dict() for cafe in db.session.scalars(query).all()]
    body = {"cafes": cafes, "count": len(cafes)}

    if location_query:
        body["matched_locations"] = matched_locations
        body["exact_match"] = exact_match

    return jsonify(body), 200


@app.route("/cafes/<uuid:cafe_id>", methods=["GET"])
def get_cafe(cafe_id):
    """Retrieves a single cafe record by its UUID."""
    cafe = db.session.get(Cafe, str(cafe_id))

    if not cafe:
        return jsonify(error={"Not found": "Cafe ID not found in database."}), 404

    return jsonify(cafe=cafe.to_dict()), 200


@app.route("/cafes", methods=["POST"])
def create_cafe():
    """
    Creates a new cafe record.
    Accepts an optional Idempotency-Key header (UUID) to serve as the record ID
    and prevent duplicate submissions on retries or double-clicks.
    """
    raw_key = request.headers.get("Idempotency-Key", "").strip()
    if raw_key:
        try:
            cafe_id = str(uuid.UUID(raw_key))
        except ValueError:
            return jsonify(error={"Bad Request": "Idempotency-Key header must be a valid UUID."}), 400

        existing_cafe = db.session.get(Cafe, cafe_id)
        if existing_cafe:
            return jsonify(
                cafe=existing_cafe.to_dict(),
                already_exists=True,
                message="This cafe already exists.",
            ), 200
    else:
        cafe_id = str(uuid.uuid4())

    data = get_payload()

    required_fields = ("name", "map_url", "img_url", "location", "seats")
    missing_fields = [
        field for field in required_fields
        if not str(data.get(field) or "").strip()
    ]

    if missing_fields:
        if data.get("coffee_price") and len(missing_fields) == len(required_fields):
            return jsonify(error={
                "Bad Request": "Missing required fields for resource creation.",
                "Hint": "To update an existing record, use the PATCH /cafes/<id> endpoint.",
            }), 400

        return jsonify(error={
            "Bad Request": f"Missing required fields: {', '.join(missing_fields)}"
        }), 400

    try:
        formatted_price = parse_coffee_price(data.get("coffee_price"))
    except ValueError as exc:
        return jsonify(error={"Bad Request": str(exc)}), 400

    new_cafe = Cafe(
        id=cafe_id,
        name=str(data.get("name")).strip(),
        map_url=str(data.get("map_url")).strip(),
        img_url=str(data.get("img_url")).strip(),
        location=str(data.get("location")).strip(),
        seats=str(data.get("seats")).strip(),
        coffee_price=formatted_price,
        has_toilet=to_bool(data.get("has_toilet")),
        has_wifi=to_bool(data.get("has_wifi")),
        has_sockets=to_bool(data.get("has_sockets")),
        can_take_calls=to_bool(data.get("can_take_calls")),
    )

    try:
        db.session.add(new_cafe)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing_cafe = db.session.get(Cafe, cafe_id)
        if existing_cafe:
            return jsonify(
                cafe=existing_cafe.to_dict(),
                already_exists=True,
                message="This cafe already exists.",
            ), 200

        return jsonify(error={
            "Conflict": (
                "A cafe with that name already exists. "
                "Consider adding the location if it is a new branch (e.g. Cafe - London Branch)."
            )
        }), 409

    response = jsonify(cafe=new_cafe.to_dict(), already_exists=False)
    response.status_code = 201
    response.headers["Location"] = url_for("get_cafe", cafe_id=new_cafe.id)
    return response


@app.route("/cafes/<uuid:cafe_id>", methods=["PATCH"])
def update_cafe(cafe_id):
    """
    Partially updates a cafe record.
    Accepts any subset of cafe fields as JSON (preferred) or form data.
    """
    cafe = db.session.get(Cafe, str(cafe_id))
    if not cafe:
        return jsonify(error={"Not found": "Cafe ID not found in database."}), 404

    data = get_payload()
    string_fields = ("name", "map_url", "img_url", "location", "seats")
    bool_fields = ("has_toilet", "has_wifi", "has_sockets", "can_take_calls")
    editable_fields = set(string_fields) | set(bool_fields) | {"coffee_price"}

    if not editable_fields & set(data.keys()):
        return jsonify(error={
            "Bad Request": f"No updatable fields provided. Allowed: {', '.join(sorted(editable_fields))}."
        }), 400

    updates = {}

    for field in string_fields:
        if field in data:
            value = str(data.get(field) or "").strip()
            if not value:
                return jsonify(error={"Bad Request": f"Field '{field}' cannot be empty."}), 400
            updates[field] = value

    if "coffee_price" in data:
        try:
            updates["coffee_price"] = parse_coffee_price(data.get("coffee_price"))
        except ValueError as exc:
            return jsonify(error={"Bad Request": str(exc)}), 400

    for field in bool_fields:
        if field in data:
            updates[field] = to_bool(data.get(field))

    for key, value in updates.items():
        setattr(cafe, key, value)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(error={
            "Conflict": (
                "A cafe with that name already exists. "
                "Consider adding the location if it is a new branch (e.g. Cafe - London Branch)."
            )
        }), 409

    return jsonify(cafe=cafe.to_dict()), 200


@app.route("/cafes/<uuid:cafe_id>", methods=["DELETE"])
def delete_cafe(cafe_id):
    """
    Deletes a cafe record from the database and verifies removal.
    Requires authentication via the X-API-Key request header.
    """
    provided_api_key = request.headers.get("X-API-Key", "").strip()
    if not provided_api_key:
        return jsonify(error={"Unauthorized": "Missing X-API-Key header."}), 401

    if not secrets.compare_digest(provided_api_key.encode("utf-8"), API_KEY.encode("utf-8")):
        return jsonify(error={"Forbidden": "Invalid API key."}), 403

    cafe_id_str = str(cafe_id)
    entry_to_delete = db.session.get(Cafe, cafe_id_str)
    if not entry_to_delete:
        return jsonify(error={"Not found": "Cafe ID not found in database."}), 404

    db.session.delete(entry_to_delete)
    db.session.commit()

    # Force a fresh database read rather than checking SQLAlchemy's session cache
    db.session.expire_all()
    if db.session.get(Cafe, cafe_id_str) is not None:
        return jsonify(error={"Deletion Failed": "Failed to delete the cafe from the database."}), 500

    return jsonify(success="Successfully deleted the cafe."), 200


if __name__ == "__main__":
    app.run(debug=True)