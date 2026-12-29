from pathlib import Path

import mongomock
import pytest
import yaml
from pymongo.errors import ServerSelectionTimeoutError

from app.app import create_app

DUNE = {"isbn": "978-0441172719", "title": "Dune", "year": 1990, "price": 16.68}


@pytest.fixture
def client():
    books = mongomock.MongoClient()["BOOKSTORE"]["books"]
    books.create_index("isbn", unique=True)
    return create_app(books).test_client()


def test_add_read_and_delete(client):
    created = client.post("/books", json=DUNE)
    assert created.status_code == 201
    assert created.json == DUNE
    assert client.get("/books").json == [DUNE]
    assert client.get(created.headers["Location"]).json == DUNE
    assert client.delete(f"/books/{DUNE['isbn']}").status_code == 204
    assert client.get(f"/books/{DUNE['isbn']}").status_code == 404
    assert client.delete(f"/books/{DUNE['isbn']}").status_code == 404


def test_duplicate_isbn_is_refused(client):
    client.post("/books", json=DUNE)
    assert client.post("/books", json=DUNE).status_code == 409
    assert len(client.get("/books").json) == 1


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {},
        {"isbn": "1"},
        {"isbn": " ", "title": "x"},
        {"isbn": 1, "title": "x"},
        {**DUNE, "price": "cheap"},
        {**DUNE, "year": -1},
        {**DUNE, "page": True},
        {**DUNE, "_id": "mine"},
    ],
)
def test_invalid_books_are_refused(client, body):
    assert client.post("/books", json=body).status_code == 400
    assert client.get("/books").json == []


def test_body_that_is_not_json(client):
    assert client.post("/books", data="hello").status_code == 400


def test_database_failure_returns_503():
    class Broken:
        def find(self, *_):
            raise ServerSelectionTimeoutError("down")

    assert create_app(Broken()).test_client().get("/books").status_code == 503


def test_manifests_use_the_namespace_and_hold_no_passwords():
    for path in Path("k8s").glob("*.yaml"):
        manifest = yaml.safe_load(path.read_text())
        assert manifest["kind"] == "Namespace" or manifest["metadata"]["namespace"] == "bookstore"
        assert manifest["kind"] != "Secret"
        assert "mongodb://" not in path.read_text()
