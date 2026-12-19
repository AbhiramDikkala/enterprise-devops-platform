from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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
