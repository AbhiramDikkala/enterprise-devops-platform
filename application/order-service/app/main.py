
import os
import httpx

from decimal import Decimal
from contextlib import asynccontextmanager

from fastapi import (
    Depends,
    FastAPI,
    status,
    Request,
    HTTPException,
    Header
)

from sqlalchemy import select, text
from sqlalchemy.orm import Session, selectinload

from app.schemas import OrderResponse, OrderCreate

from app.clients.product_client import (
    create_product_http_client,
    get_product
)

from app.database import get_db

from app.models import (
    Order,
    OrderItem,
    IdempotencyRecord
)

from app.idempotency import generate_request_hash
from sqlalchemy.exc import IntegrityError

# --------------------------------------------------
# Idempotency-Key validation
# --------------------------------------------------

def validate_idempotency_key(
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=255
    )
) -> str:
    key = idempotency_key.strip()

    if not key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Idempotency-Key cannot be empty"
        )

    return key


# --------------------------------------------------
# Application lifespan
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    product_service_url = os.getenv(
        "PRODUCT_SERVICE_URL",
        "http://localhost:8000"
    )

    app.state.product_client = create_product_http_client(
        product_service_url
    )

    yield

    app.state.product_client.close()


app = FastAPI(
    title="Order Service",
    lifespan=lifespan
)


# --------------------------------------------------
# Health endpoint
# --------------------------------------------------

@app.get("/health/live")
def health_live():
    return {"status": "alive"}

@app.get("/health/ready")
def health_ready(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable"
        )


# --------------------------------------------------
# Get all orders
# --------------------------------------------------

@app.get(
    "/api/v1/orders",
    response_model=list[OrderResponse]
)
def get_orders(db: Session = Depends(get_db)):

    statement = (
        select(Order)
        .options(selectinload(Order.items))
    )

    orders = db.scalars(statement).all()

    return orders


# --------------------------------------------------
# Create order with idempotency support
# --------------------------------------------------

@app.post(
    "/api/v1/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED
)
def create_order(
    order_data: OrderCreate,
    request: Request,
    idempotency_key: str = Depends(validate_idempotency_key),
    db: Session = Depends(get_db),
):

    # Step 1: Generate request hash
    request_hash = generate_request_hash(order_data)

    # Step 2: Check whether this key has already been used
    existing_record = db.scalar(
        select(IdempotencyRecord).where(
            IdempotencyRecord.idempotency_key == idempotency_key
        )
    )

    if existing_record:

        # Same key with a different request payload
        if existing_record.request_hash != request_hash:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Idempotency-Key already used with a different request"
            )

        # Same key and same payload: return the original order
        existing_order = db.scalar(
            select(Order)
            .options(selectinload(Order.items))
            .where(
                Order.order_id == existing_record.order_id
            )
        )

        return existing_order

    # Step 3: Close the read transaction before external HTTP calls
    db.rollback()

    product_client = request.app.state.product_client

    order_items = []
    total_amount = Decimal("0.00")
    order_currency = None

    # Step 4: Aggregate quantities by product ID
    requested_quantities = {}

    for item in order_data.items:
        product_id = item.product_id

        requested_quantities[product_id] = (
            requested_quantities.get(product_id, 0)
            + item.quantity
        )

    # Step 5: Retrieve and validate each unique product
    for product_id, quantity in requested_quantities.items():

        try:
            product = get_product(
                product_client,
                product_id
            )

        except httpx.HTTPStatusError as exc:

            if exc.response.status_code == 404:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Product {product_id} not found"
                )

            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Product Service returned an unsuccessful response"
            )

        except httpx.RequestError:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Product Service is currently unavailable"
            )

        # Step 6: Check aggregated inventory requirement
        available_quantity = product["available_quantity"]

        if available_quantity < quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient inventory for product {product_id}"
            )

        # Step 7: Ensure all products use the same currency
        product_currency = product["currency"]

        if order_currency is None:
            order_currency = product_currency

        elif order_currency != product_currency:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Products with different currencies cannot be combined"
            )

        # Step 8: Calculate subtotal using Decimal
        unit_price = Decimal(product["price"])

        subtotal = unit_price * quantity

        total_amount += subtotal

        # Step 9: Prepare order item snapshot
        order_item = OrderItem(
            product_id=product["product_id"],
            product_name=product["name"],
            unit_price=unit_price,
            quantity=quantity,
            subtotal=subtotal
        )

        order_items.append(order_item)

    # Step 10: Create the order
    order = Order(
        customer_id=order_data.customer_id,
        total_amount=total_amount,
        currency=order_currency,
        items=order_items
    )

    # Step 11: Persist order and idempotency record atomically
    try:
        with db.begin():
            # Insert the order and its order items first
            db.add(order)
            db.flush()

            # Insert the idempotency record using the generated order ID
            idempotency_record = IdempotencyRecord(
                idempotency_key=idempotency_key,
                request_hash=request_hash,
                order_id=order.order_id
            )

            db.add(idempotency_record)
            db.flush()

    except IntegrityError:
        # The transaction has been rolled back.
        # Check whether another concurrent request used this key.
        existing_record = db.scalar(
            select(IdempotencyRecord).where(
                IdempotencyRecord.idempotency_key == idempotency_key
            )
        )

        if existing_record:
            if existing_record.request_hash != request_hash:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Idempotency-Key already used with a different request"
                )

            existing_order = db.scalar(
                select(Order)
                .options(selectinload(Order.items))
                .where(Order.order_id == existing_record.order_id)
            )

            return existing_order

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create order"
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create order"
        )

    return order
