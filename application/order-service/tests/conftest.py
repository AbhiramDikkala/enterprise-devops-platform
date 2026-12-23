
import os

import pytest
from sqlalchemy import text
from fastapi.testclient import TestClient


# Safety guard: require explicit test database selection.
if os.getenv("POSTGRES_DB") != "orderdb_test":
    raise RuntimeError(
        "Tests aborted. Set POSTGRES_DB=orderdb_test before running pytest."
    )

from app.database import engine
from app.main import app


if engine.url.database != "orderdb_test":
    raise RuntimeError(
        f"Unsafe database selected: {engine.url.database}"
    )


@pytest.fixture
def clean_database():
    """Clear test data and reset generated IDs."""

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                TRUNCATE TABLE
                    idempotency_records,
                    order_items,
                    orders
                RESTART IDENTITY CASCADE
                """
            )
        )

    yield


@pytest.fixture
def client(clean_database, monkeypatch):
    """Create a TestClient and mock Product Service."""

    def mock_get_product(client, product_id):
        products = {
            101: {
                "product_id": 101,
                "name": "ThinkPad",
                "description": "Business laptop",
                "price": "75000.00",
                "currency": "INR",
                "available_quantity": 100,
            },
            102: {
                "product_id": 102,
                "name": "Monitor",
                "description": "External monitor",
                "price": "12500.50",
                "currency": "INR",
                "available_quantity": 100,
            },
        }

        if product_id not in products:
            raise Exception(f"Unexpected product ID: {product_id}")

        return products[product_id]

    monkeypatch.setattr(
        "app.main.get_product",
        mock_get_product
    )

    with TestClient(app) as test_client:
        yield test_client
