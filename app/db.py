from flask import current_app
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

_client = None


def get_mongo_client() -> MongoClient:
    """Return a shared PyMongo client configured for the Flask app."""
    global _client
    if _client is None:
        uri = current_app.config["MONGO_URI"]
        timeout_ms = current_app.config.get("MONGO_TIMEOUT_MS", 2500)
        _client = MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)
    return _client


def get_db():
    """Return the configured MongoDB database instance."""
    client = get_mongo_client()
    return client[current_app.config["MONGO_DB_NAME"]]


def check_db_connection() -> tuple[bool, str]:
    """Ping MongoDB and return (is_connected, message)."""
    try:
        client = get_mongo_client()
        client.admin.command("ping")
        return True, "Connected to local MongoDB"
    except PyMongoError as exc:
        return False, f"MongoDB unavailable: {exc}"


def ensure_indexes() -> None:
    """Create unique and query indexes if MongoDB is reachable."""
    try:
        db = get_db()
        db.users.create_index([("email", ASCENDING)], unique=True)
        db.departments.create_index([("slug", ASCENDING)], unique=True)
        db.doctors.create_index([("department", ASCENDING)])
        db.appointments.create_index(
            [("doctor_id", ASCENDING), ("appointment_date", ASCENDING), ("time_slot", ASCENDING)]
        )
    except PyMongoError:
        # App can still boot and render public pages even if mongod is not started yet.
        pass
