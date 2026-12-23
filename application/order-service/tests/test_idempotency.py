
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import text

from app.database import engine


ORDER_PAYLOAD = {
    "customer_id": 1003,
    "items": [
        {
            "product_id": 101,
            "quantity": 2,
        }
    ],
}


def get_database_counts():
    """Return the number of orders, items and idempotency records."""

    with engine.connect() as connection:
        orders = connection.execute(
            text("SELECT COUNT(*) FROM orders")
        ).scalar_one()

        items = connection.execute(
            text("SELECT COUNT(*) FROM order_items")
        ).scalar_one()

        records = connection.execute(
            text("SELECT COUNT(*) FROM idempotency_records")
        ).scalar_one()

    return {
        "orders": orders,
        "items": items,
        "records": records,
    }


def create_order(client, key, payload=None):
    return client.post(
        "/api/v1/orders",
        headers={"Idempotency-Key": key},
        json=payload or ORDER_PAYLOAD,
    )


def test_first_request_creates_order(client):
    response = create_order(client, "test-first-request")

    assert response.status_code == 201

    data = response.json()

    assert data["order_id"] is not None
    assert data["customer_id"] == 1003
    assert data["status"] == "PENDING"
    assert data["total_amount"] == "150000.00"

    counts = get_database_counts()

    assert counts == {
        "orders": 1,
        "items": 1,
        "records": 1,
    }


def test_same_key_same_payload_returns_existing_order(client):
    first_response = create_order(
        client,
        "test-replay-request",
    )

    second_response = create_order(
        client,
        "test-replay-request",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert (
        first_response.json()["order_id"]
        == second_response.json()["order_id"]
    )

    counts = get_database_counts()

    assert counts == {
        "orders": 1,
        "items": 1,
        "records": 1,
    }


def test_same_key_different_payload_returns_conflict(client):
    first_response = create_order(
        client,
        "test-conflicting-request",
    )

    different_payload = {
        "customer_id": 1003,
        "items": [
            {
                "product_id": 101,
                "quantity": 3,
            }
        ],
    }

    second_response = create_order(
        client,
        "test-conflicting-request",
        different_payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409

    assert second_response.json()["detail"] == (
        "Idempotency-Key already used with a different request"
    )

    counts = get_database_counts()

    assert counts == {
        "orders": 1,
        "items": 1,
        "records": 1,
    }


def test_different_keys_create_separate_orders(client):
    first_response = create_order(
        client,
        "test-independent-key-1",
    )

    second_response = create_order(
        client,
        "test-independent-key-2",
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert (
        first_response.json()["order_id"]
        != second_response.json()["order_id"]
    )

    counts = get_database_counts()

    assert counts == {
        "orders": 2,
        "items": 2,
        "records": 2,
    }


def test_concurrent_same_key_requests_create_one_order(client, monkeypatch):
    # Synchronize both requests after their initial idempotency lookup.
    barrier = Barrier(2)

    def synchronized_product_lookup(http_client, product_id):
        barrier.wait(timeout=10)

        return {
            "product_id": 101,
            "name": "ThinkPad",
            "description": "Business laptop",
            "price": "75000.00",
            "currency": "INR",
            "available_quantity": 100,
        }

    monkeypatch.setattr(
        "app.main.get_product",
        synchronized_product_lookup,
    )

    def submit_request():
        return create_order(
            client,
            "test-concurrent-request",
        )

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(submit_request)
            for _ in range(2)
        ]

        responses = [
            future.result(timeout=20)
            for future in futures
        ]

    assert all(response.status_code == 201 for response in responses)

    first_order = responses[0].json()
    second_order = responses[1].json()

    assert first_order["order_id"] == second_order["order_id"]

    counts = get_database_counts()

    assert counts == {
        "orders": 1,
        "items": 1,
        "records": 1,
    }
