"""Bookstore REST API backed by MongoDB."""

import os

from flask import Flask, jsonify, request
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

REQUIRED = {"isbn": str, "title": str}
OPTIONAL = {
    "year": int,
    "price": (int, float),
    "page": int,
    "category": str,
    "coverPhoto": str,
    "publisher": dict,
    "author": dict,
}


def validate(book):
    """Return an error message, or None when the book can be stored."""
    if not isinstance(book, dict):
        return "the request body must be a JSON object"
    for field, kind in REQUIRED.items():
        if not isinstance(book.get(field), kind) or not book[field].strip():
            return f"'{field}' is required and must be a non-empty string"
    for field, value in book.items():
        if field in REQUIRED:
            continue
        if field not in OPTIONAL:
            return f"unknown field '{field}'"
        if isinstance(value, bool) or not isinstance(value, OPTIONAL[field]):
            return f"'{field}' has the wrong type"
        if field in ("year", "price", "page") and value < 0:
            return f"'{field}' must not be negative"
    return None


def create_app(books=None):
    if books is None:
        client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000)
        books = client["BOOKSTORE"]["books"]

    app = Flask(__name__)

    @app.errorhandler(PyMongoError)
    def database_error(error):
        app.logger.error("database error: %s", error)
        return {"error": "database unavailable"}, 503

    @app.get("/live")
    def live():
        return {"status": "ok"}

    @app.get("/health")
    def health():
        books.database.command("ping")
        return {"status": "ok", "mongo": "ok"}

    @app.get("/books")
    def list_books():
        return jsonify(list(books.find({}, {"_id": 0})))

    @app.post("/books")
    def add_book():
        book = request.get_json(silent=True)
        problem = validate(book)
        if problem:
            return {"error": problem}, 400
        try:
            # insert_one adds an ObjectId to the dict it gets, and JSON cannot hold one.
            books.insert_one(dict(book))
        except DuplicateKeyError:
            return {"error": "a book with this isbn already exists"}, 409
        return book, 201, {"Location": f"/books/{book['isbn']}"}

    @app.get("/books/<isbn>")
    def get_book(isbn):
        book = books.find_one({"isbn": isbn}, {"_id": 0})
        return book or ({"error": "not found"}, 404)

    @app.delete("/books/<isbn>")
    def delete_book(isbn):
        if books.delete_one({"isbn": isbn}).deleted_count == 0:
            return {"error": "not found"}, 404
        return "", 204

    return app
