"""All database access. Every user-data function requires a user_id and filters by it."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import DuplicateKeyError

from . import config


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uid(user_id) -> ObjectId:
    return ObjectId(str(user_id))


class Database:
    def __init__(self, database):
        self.db = database
        self.users = database["users"]
        self.detections = database["detections"]
        self.achievements = database["achievements"]
        self.attempts = database["login_attempts"]
        self.users.create_index("email", unique=True)
        self.detections.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
        self.detections.create_index([("user_id", ASCENDING), ("dedupe_key", ASCENDING)], unique=True)
        self.achievements.create_index([("user_id", ASCENDING), ("key", ASCENDING)], unique=True)
        self.attempts.create_index([("key", ASCENDING), ("at", ASCENDING)])
        self.attempts.create_index("at", expireAfterSeconds=3600)

    def healthy(self) -> bool:
        if config.demo_mode():
            return True
        try:
            self.db.client.admin.command("ping")
            return True
        except Exception:
            return False

    # users
    def public_user(self, user_id):
        """User record without the password hash."""
        doc = self.users.find_one({"_id": _uid(user_id)}, {"password_hash": 0})
        if doc:
            doc["preferences"] = {**config.DEFAULT_PREFERENCES, **doc.get("preferences", {})}
        return doc

    def update_name(self, user_id, name: str):
        self.users.update_one({"_id": _uid(user_id)}, {"$set": {"name": name}})

    def update_preferences(self, user_id, preferences: dict):
        clean = {k: preferences[k] for k in config.DEFAULT_PREFERENCES if k in preferences}
        self.users.update_one({"_id": _uid(user_id)}, {"$set": {"preferences": clean}})

    # detections
    def save_detection(self, user_id, source: str, detector: str, faces: list, dedupe_key: str, at=None) -> bool:
        """Stores results only, never image data. Returns False for a duplicate."""
        if not faces:
            return False
        try:
            self.detections.insert_one({
                "user_id": _uid(user_id), "created_at": at or utcnow(), "source": source,
                "detector": detector, "dedupe_key": dedupe_key, "face_count": len(faces), "faces": faces,
            })
            return True
        except DuplicateKeyError:
            return False

    def list_detections(self, user_id, start=None, end=None, source=None) -> list:
        query = {"user_id": _uid(user_id)}
        if start or end:
            query["created_at"] = {}
            if start:
                query["created_at"]["$gte"] = start
            if end:
                query["created_at"]["$lt"] = end
        if source:
            query["source"] = str(source)
        return list(self.detections.find(query).sort("created_at", DESCENDING))

    def delete_detection(self, user_id, detection_id) -> bool:
        result = self.detections.delete_one({"_id": ObjectId(str(detection_id)), "user_id": _uid(user_id)})
        return result.deleted_count == 1

    def clear_history(self, user_id) -> int:
        return self.detections.delete_many({"user_id": _uid(user_id)}).deleted_count

    # achievements
    def unlocked(self, user_id) -> dict:
        return {d["key"]: d["unlocked_at"] for d in self.achievements.find({"user_id": _uid(user_id)})}

    def unlock(self, user_id, key: str) -> bool:
        try:
            self.achievements.insert_one({"user_id": _uid(user_id), "key": key, "unlocked_at": utcnow()})
            return True
        except DuplicateKeyError:
            return False


def connect() -> Database:
    if config.demo_mode():
        import mongomock
        return Database(mongomock.MongoClient(tz_aware=True)["emotionai_demo"])
    uri = config.env("MONGODB_URI")
    if not uri:
        raise RuntimeError("MONGODB_URI is not set")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
    client.admin.command("ping")
    return Database(client[config.env("MONGODB_DB", "emotionai_v2")])
