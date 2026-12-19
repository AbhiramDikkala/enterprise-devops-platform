from copy import deepcopy

import pytest
import app.main as product_app
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_products():
    original_products = deepcopy(product_app.products)

    yield

    product_app.products.clear()
    product_app.products.extend(original_products)

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_get_all_products():
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_get_existing_product():
    response = client.get("/api/v1/products/101")

    assert response.status_code == 200
    assert response.json()["name"] == "Laptop"


def test_get_non_existing_product():
    response = client.get("/api/v1/products/999")

    assert response.status_code == 404


def test_invalid_product_id():
    response = client.get("/api/v1/products/abc")

    assert response.status_code == 422

def test_create_product():
    response = client.post(
        "/api/v1/products",
        json={
            "product_id": 104,
            "name": "Mouse",
            "description": "Wireless mouse",
            "price": 1200,
            "currency": "INR",
            "available_quantity": 25
        }
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Mouse"


def test_create_duplicate_product():
    product = {
        "product_id": 101,
        "name": "Duplicate Laptop",
        "description": "Duplicate product",
        "price": 50000,
        "currency": "INR",
        "available_quantity": 10
    }

    response = client.post("/api/v1/products", json=product)

    assert response.status_code == 409


def test_create_product_with_negative_price():
    response = client.post(
        "/api/v1/products",
        json={
            "product_id": 105,
            "name": "Gaming Mouse",
            "description": "Gaming mouse",
            "price": -500,
            "currency": "INR",
            "available_quantity": 10
        }
    )

    assert response.status_code == 422


def test_create_product_with_negative_quantity():
    response = client.post(
        "/api/v1/products",
        json={
            "product_id": 106,
            "name": "Keyboard",
            "description": "Mechanical keyboard",
            "price": 3500,
            "currency": "INR",
            "available_quantity": -5
        }
    )

    assert response.status_code == 422

def test_update_product():
    response = client.put(
        "/api/v1/products/101",
        json={
            "name": "Updated Laptop",
            "description": "Updated business laptop",
            "price": 55000,
            "currency": "INR",
            "available_quantity": 20
        }
    )

    assert response.status_code == 200
    assert response.json()["product_id"] == 101
    assert response.json()["name"] == "Updated Laptop"
    assert response.json()["price"] == 55000


def test_update_non_existing_product():
    response = client.put(
        "/api/v1/products/999",
        json={
            "name": "Unknown Product",
            "description": "Test product",
            "price": 1000,
            "currency": "INR",
            "available_quantity": 5
        }
    )

    assert response.status_code == 404


def test_update_product_with_invalid_price():
    response = client.put(
        "/api/v1/products/101",
        json={
            "name": "Updated Laptop",
            "description": "Updated laptop",
            "price": -100,
            "currency": "INR",
            "available_quantity": 20
        }
    )

    assert response.status_code == 422

def test_patch_product_price_only():
    response = client.patch(
        "/api/v1/products/102",
        json={"price": 20000}
    )

    assert response.status_code == 200
    assert response.json()["price"] == 20000
    assert response.json()["name"] == "Monitor"
    assert response.json()["available_quantity"] == 20


def test_patch_multiple_product_fields():
    response = client.patch(
        "/api/v1/products/102",
        json={
            "price": 21000,
            "available_quantity": 15
        }
    )

    assert response.status_code == 200
    assert response.json()["price"] == 21000
    assert response.json()["available_quantity"] == 15


def test_patch_non_existing_product():
    response = client.patch(
        "/api/v1/products/999",
        json={"price": 1000}
    )

    assert response.status_code == 404


def test_patch_product_with_invalid_price():
    response = client.patch(
        "/api/v1/products/102",
        json={"price": -100}
    )

    assert response.status_code == 422


def test_delete_product():
    response = client.delete("/api/v1/products/103")

    assert response.status_code == 204
    assert response.content == b""


def test_delete_non_existing_product():
    response = client.delete("/api/v1/products/999")

    assert response.status_code == 404


def test_deleted_product_cannot_be_retrieved():
    client.delete("/api/v1/products/103")

    response = client.get("/api/v1/products/103")

    assert response.status_code == 404


def test_product_availability():
    response = client.get(
        "/api/v1/products/101/availability"
    )

    assert response.status_code == 200
    assert response.json()["available"] is True
    assert response.json()["available_quantity"] == 15


def test_product_out_of_stock():
    client.patch(
        "/api/v1/products/101",
        json={"available_quantity": 0}
    )

    response = client.get(
        "/api/v1/products/101/availability"
    )

    assert response.status_code == 200
    assert response.json()["available"] is False
    assert response.json()["available_quantity"] == 0


def test_availability_for_non_existing_product():
    response = client.get(
        "/api/v1/products/999/availability"
    )

    assert response.status_code == 404
