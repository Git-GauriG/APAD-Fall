from pymongo import MongoClient, ASCENDING
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from config import config

def get_client() -> MongoClient:
    # tlsAllowInvalidCertificates=True mirrors monolith's connection approach
    return MongoClient(config.get_mongodb_connection_string(), tlsAllowInvalidCertificates=True)

def ensure_indexes(client: MongoClient):
    db = client[config.mongo_database]
    sessions = db["sessions"]
    # TTL index on expiresAt; Mongo requires the field to be a UTC Date
    sessions.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0)

def find_user_by_userId(client: MongoClient, userId: str):
    return client[config.mongo_database]["users"].find_one({"userId": userId})

def create_session(client: MongoClient, userId: str) -> Tuple[str, datetime]:
    from secrets import token_urlsafe
    token = token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=config.session_ttl_seconds)
    client[config.mongo_database]["sessions"].insert_one({
        "token": token,
        "userId": userId,
        "createdAt": datetime.now(timezone.utc),
        "expiresAt": expires_at
    })
    return token, expires_at

def get_session(client: MongoClient, token: str) -> Optional[dict]:
    return client[config.mongo_database]["sessions"].find_one({"token": token})

def delete_session(client: MongoClient, token: str) -> int:
    res = client[config.mongo_database]["sessions"].delete_one({"token": token})
    return res.deleted_count


def create_user(client: MongoClient, userId: str, encrypted_password: str) -> bool:
    """Create a new user document in the users collection.

    Returns True if the user was created, or False if the userId already exists.
    """
    db = client[config.mongo_database]
    users = db["users"]
    existing = users.find_one({"userId": userId})
    if existing:
        return False

    doc = {
        "userId": userId,
        "password": encrypted_password,
        "projects": [],  # default empty projects list for compatibility
    }
    users.insert_one(doc)
    return True
