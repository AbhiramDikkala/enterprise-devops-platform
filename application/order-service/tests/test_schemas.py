import pytest
from pydantic import ValidationError

from app.schemas import OrderCreate


def test_valid_order_request():
    order = OrderCreate(
        customer_id=1003,
        items=[
            {
                "product_id": 101,
                "quantity": 2,
            }
        ],
    )

    assert order.customer_id == 1003
    assert order.items[0].product_id == 101
    assert order.items[0].quantity == 2


def test_empty_order_items_rejected():
    with pytest.raises(ValidationError):
        OrderCreate(
            customer_id=1003,
            items=[],
        )


def test_invalid_customer_id_rejected():
    with pytest.raises(ValidationError):
        OrderCreate(
            customer_id="abc",
            items=[
                {"product_id": 101, "quantity": 2}
            ],
        )


def test_client_price_rejected():
    with pytest.raises(ValidationError):
        OrderCreate(
            customer_id=1003,
            items=[
                {
                    "product_id": 101,
                    "quantity": 2,
                    "unit_price": 1,
                }
            ],
        )
