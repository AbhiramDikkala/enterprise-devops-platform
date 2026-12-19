import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


# Create an isolated in-memory SQLite database for testing.
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_test_database():
    # Create fresh database tables before each test.
    Base.metadata.create_all(bind=test_engine)

    app.dependency_overrides[get_db] = override_get_db

    # Insert initial test data.
    db = TestingSessionLocal()

    from app.models import Product

    test_products = [
        Product(
            product_id=101,
            name="Laptop",
            description="Business laptop",
            price=50000,
            currency="INR",
            available_quantity=15,
        ),
        Product(
            product_id=102,
            name="Monitor",
            description="Full HD monitor",
            price=15000,
            currency="INR",
            available_quantity=20,
        ),
        Product(
            product_id=103,
            name="Keyboard",
            description="Mechanical keyboard",
            price=3000,
            currency="INR",
            available_quantity=10,
        ),
    ]

    db.add_all(test_products)
    db.commit()
    db.close()

    yield

    # Remove test tables and dependency overrides after each test.
    Base.metadata.drop_all(bind=test_engine)
    app.dependency_overrides.clear()


client = TestClient(app)


def test_liveness_check():
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "alive"
    }


def test_readiness_check():
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected"
    }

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
            "available_quantity": 25,
        },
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
        "available_quantity": 10,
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
            "available_quantity": 10,
        },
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
            "available_quantity": -5,
        },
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
            "available_quantity": 20,
        },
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
            "available_quantity": 5,
        },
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
            "available_quantity": 20,
        },
    )

    assert response.status_code == 422


def test_patch_product_price_only():
    response = client.patch(
        "/api/v1/products/102",
        json={"price": 20000},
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
            "available_quantity": 15,
        },
    )

    assert response.status_code == 200
    assert response.json()["price"] == 21000
    assert response.json()["available_quantity"] == 15


def test_patch_non_existing_product():
    response = client.patch(
        "/api/v1/products/999",
        json={"price": 1000},
    )

    assert response.status_code == 404


def test_patch_product_with_invalid_price():
    response = client.patch(
        "/api/v1/products/102",
        json={"price": -100},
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
    response = client.get("/api/v1/products/101/availability")

    assert response.status_code == 200
    assert response.json()["available"] is True
    assert response.json()["available_quantity"] == 15


def test_product_out_of_stock():
    client.patch(
        "/api/v1/products/101",
        json={"available_quantity": 0},
    )

    response = client.get("/api/v1/products/101/availability")

    assert response.status_code == 200
    assert response.json()["available"] is False
    assert response.json()["available_quantity"] == 0


def test_availability_for_non_existing_product():
    response = client.get("/api/v1/products/999/availability")

    assert response.status_code == 404

