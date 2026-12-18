# Order Service — API Contract

## 1. Overview

The Order Service manages customer orders and their lifecycle.

It communicates with the Product Service to validate product information and availability.

**Base URL:** `/api/v1/orders`

## 2. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/orders` | Create an order |
| GET | `/api/v1/orders` | List orders |
| GET | `/api/v1/orders/{order_id}` | Retrieve an order |
| PATCH | `/api/v1/orders/{order_id}/status` | Update order status |
| DELETE | `/api/v1/orders/{order_id}` | Cancel an order |

## 3. Order Data Model

| Field | Type | Description |
|---|---|---|
| order_id | Integer | Unique order identifier |
| customer_id | Integer | Customer identifier |
| items | Array | Products included in the order |
| product_id | Integer | Product identifier |
| product_name | String | Product name snapshot |
| quantity | Integer | Ordered quantity |
| unit_price | Decimal | Product price at purchase time |
| total_amount | Decimal | Total order amount |
| status | String | Current order status |

## 4. API Examples

### 4.1 Create an Order

**Request**

POST `/api/v1/orders`

```json
{
  "customer_id": 501,
  "items": [
    {
      "product_id": 101,
      "quantity": 2
    }
  ]
}
```

**Success Response — HTTP 201**

```json
{
  "order_id": 1001,
  "customer_id": 501,
  "items": [
    {
      "product_id": 101,
      "product_name": "Laptop",
      "quantity": 2,
      "unit_price": 50000
    }
  ],
  "total_amount": 100000,
  "status": "CREATED"
}
```

### 4.2 Order Not Found

**Response — HTTP 404**

```json
{
  "error": "ORDER_NOT_FOUND",
  "message": "Order with ID 1001 was not found"
}
```

## 5. HTTP Status Codes

| Status Code | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Order created |
| 204 | Cancellation successful |
| 400 | Invalid request |
| 404 | Order not found |
| 409 | Conflict, such as invalid order state |
| 500 | Internal server error |

## 6. Order Lifecycle

Initial order statuses:

- CREATED
- CONFIRMED
- CANCELLED

The application will validate permitted status transitions.

## 7. Data Ownership

- Order Service exclusively owns order data.
- Order data is stored in `orders_db`.
- Product information is retrieved through Product Service APIs.
- Product name and price are stored as snapshots in order records.
- Order Service must not directly access `products_db`.

## 8. Order Creation Workflow

1. Receive the order request.
2. Validate the request payload.
3. Contact Product Service to retrieve product information.
4. Validate product availability.
5. Calculate the order total using the retrieved prices.
6. Save the order and item snapshots in `orders_db`.
7. Return the created order to the caller.
