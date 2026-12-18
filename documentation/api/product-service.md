# Product Service — API Contract

## 1. Overview

The Product Service manages the product catalogue and inventory.

It exposes REST APIs using JSON for communication with other services.

**Base URL:** `/api/v1/products`

## 2. API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/v1/products` | List all products |
| GET | `/api/v1/products/{product_id}` | Retrieve a product |
| POST | `/api/v1/products` | Create a product |
| PUT | `/api/v1/products/{product_id}` | Update a product |
| DELETE | `/api/v1/products/{product_id}` | Delete a product |
| GET | `/api/v1/products/{product_id}/availability` | Check product availability |

## 3. Product Data Model

| Field | Type | Description |
|---|---|---|
| product_id | Integer | Unique product identifier |
| name | String | Product name |
| description | String | Product description |
| price | Decimal | Product price |
| currency | String | Currency code |
| available_quantity | Integer | Available inventory |

## 4. API Examples

### 4.1 Retrieve a Product

**Request**

GET `/api/v1/products/101`

**Success Response — HTTP 200**

```json
{
  "product_id": 101,
  "name": "Laptop",
  "description": "Business laptop",
  "price": 50000,
  "currency": "INR",
  "available_quantity": 15
}
```

### 4.2 Product Not Found

**Response — HTTP 404**

```json
{
  "error": "PRODUCT_NOT_FOUND",
  "message": "Product with ID 101 was not found"
}
```

## 5. HTTP Status Codes

| Status Code | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Resource created |
| 204 | Resource deleted successfully |
| 400 | Invalid request |
| 404 | Product not found |
| 409 | Conflict, such as duplicate product |
| 500 | Internal server error |

## 6. API Versioning

All endpoints use `/api/v1/`.

Breaking API changes will be introduced through a new API version to maintain compatibility with existing consumers.

## 7. Data Ownership

- Product Service exclusively owns product catalogue and inventory data.
- Product data is stored in `products_db`.
- Other services must retrieve product information through Product Service APIs.
- Other services must not directly access `products_db`.
