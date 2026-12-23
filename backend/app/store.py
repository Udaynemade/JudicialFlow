
"""Storage adapter: MongoDB with a safe in-memory fallback."""

import os
from threading import RLock
from typing import Any

from pymongo import MongoClient
from pymongo.errors import PyMongoError


# In-memory storage is used when MongoDB is unavailable.
_memory_cases: list[dict[str, Any]] = []
_lock = RLock()

_client: MongoClient | None = None
_collection = None
_checked_uri: str | None = None


def _normalize_id(case_id: Any) -> str:
    """Normalize an ID for reliable string-based comparison."""
    return str(case_id).strip() if case_id is not None else ""


def collection():
    """Return the MongoDB collection if a connection is available."""
    global _client, _collection, _checked_uri

    uri = os.getenv("MONGODB_URI", "").strip()

    if not uri:
        return None

    if _collection is not None and _checked_uri == uri:
        return _collection

    try:
        client = MongoClient(
            uri,
            serverSelectionTimeoutMS=1500,
            connectTimeoutMS=1500,
        )

        # Verify the connection before using MongoDB.
        client.admin.command("ping")

        database_name = os.getenv(
            "MONGODB_DATABASE",
            "judicial_case_prioritization",
        )

        _client = client
        _collection = client[database_name]["cases"]
        _checked_uri = uri

        return _collection

    except Exception as exc:
        print(f"MongoDB unavailable; using in-memory storage: {exc}")

        try:
            client.close()
        except Exception:
            pass

        _client = None
        _collection = None
        _checked_uri = uri

        return None


def get_all() -> list[dict[str, Any]]:
    """Return all stored cases as independent dictionaries."""
    col = collection()

    if col is not None:
        try:
            documents = list(col.find({}, {"_id": 0}))
            return [dict(document) for document in documents]

        except PyMongoError as exc:
            print(f"MongoDB read failed; using in-memory data: {exc}")

    with _lock:
        return [dict(case) for case in _memory_cases]


def get_by_id(case_id: str) -> dict[str, Any] | None:
    """Find a case by its ID in the active storage."""
    wanted_id = _normalize_id(case_id)

    if not wanted_id:
        return None

    col = collection()

    if col is not None:
        try:
            document = col.find_one(
                {"id": wanted_id},
                {"_id": 0},
            )

            if document is not None:
                return dict(document)

        except PyMongoError as exc:
            print(f"MongoDB lookup failed; checking memory: {exc}")

    with _lock:
        for case in _memory_cases:
            if _normalize_id(case.get("id")) == wanted_id:
                return dict(case)

    return None


def save(case: dict[str, Any]) -> dict[str, Any]:
    """Insert or replace a case using its ID."""
    saved = dict(case)
    case_id = _normalize_id(saved.get("id"))

    if not case_id:
        raise ValueError("A case must have a non-empty ID before saving.")

    saved["id"] = case_id

    col = collection()

    if col is not None:
        try:
            col.replace_one(
                {"id": case_id},
                saved,
                upsert=True,
            )
            return dict(saved)

        except PyMongoError as exc:
            print(f"MongoDB write failed; using in-memory storage: {exc}")

    with _lock:
        for index, existing in enumerate(_memory_cases):
            if _normalize_id(existing.get("id")) == case_id:
                _memory_cases[index] = dict(saved)
                return dict(saved)

        _memory_cases.append(dict(saved))

    return dict(saved)


def delete(case_id: str) -> bool:
    """Delete a case by ID. Return True when a record is removed."""
    wanted_id = _normalize_id(case_id)

    if not wanted_id:
        return False

    col = collection()

    if col is not None:
        try:
            result = col.delete_one({"id": wanted_id})

            if result.deleted_count:
                return True

        except PyMongoError as exc:
            print(f"MongoDB delete failed; checking memory: {exc}")

    global _memory_cases

    with _lock:
        old_length = len(_memory_cases)

        _memory_cases = [
            case
            for case in _memory_cases
            if _normalize_id(case.get("id")) != wanted_id
        ]

        return len(_memory_cases) < old_length
