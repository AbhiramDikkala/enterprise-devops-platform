# Product Service API

## 1. Overview

The Product Service is a backend microservice responsible for managing the product catalogue and inventory availability in the Enterprise DevOps Platform.

It exposes REST APIs using FastAPI and persists product data in PostgreSQL through SQLAlchemy ORM.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.12 |
| API Framework | FastAPI |
| ASGI Server | Uvicorn |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy |
| Database Driver | Psycopg |
| Configuration | python-dotenv |
| Testing | Pytest, FastAPI TestClient |

## 3. Application Structure

```text
product-service/
├── app/
│   ├── main.py
│   ├── database.py
│   └── models.py
├── tests/
│   └── test_products.py
├── requirements.txt
└── .env
```

### File Responsibilities

- `main.py`: Defines API endpoints, request validation and application logic.
- `database.py`: Configures SQLAlchemy engine, database sessions and table creation.
- `models.py`: Defines SQLAlchemy database models.
- `tests/test_products.py`: Contains automated API tests.
- `requirements.txt`: Records Python dependencies.
- `.env`: Stores local database configuration. This file must not be committed.

## 4. Database Design

Database: `productdb`

Table: `products`

| Column | Data Type | Constraint |
|---|---|---|
| product_id | Integer | Primary Key |
| name | VARCHAR(100) | NOT NULL |
| description | VARCHAR(500) | NOT NULL |
| price | FLOAT | NOT NULL |
| currency | VARCHAR(3) | NOT NULL |
| available_quantity | Integer | NOT NULL |

PostgreSQL runs in a Docker container with a persistent Docker volume.

SQLAlchemy handles database connectivity and ORM operations.

## 5. API Endpoints

Base path: `/api/v1/products`

| Method | Endpoint | Description | Success |
|---|---|---|---|
| GET | `/health` | Health check | 200 |
| GET | `/api/v1/products` | Retrieve all products | 200 |
| GET | `/api/v1/products/{product_id}` | Retrieve a product | 200 |
| POST | `/api/v1/products` | Create a product | 201 |
| PUT | `/api/v1/products/{product_id}` | Replace product details | 200 |
| PATCH | `/api/v1/products/{product_id}` | Partially update a product | 200 |
| DELETE | `/api/v1/products/{product_id}` | Delete a product | 204 |
| GET | `/api/v1/products/{product_id}/availability` | Check inventory availability | 200 |

### HTTP Error Responses

| Status Code | Meaning |
|---|---|
| 404 | Product not found |
| 409 | Product already exists |
| 422 | Request validation failed |

## 6. Database Session Management

The application uses SQLAlchemy sessions through FastAPI dependency injection.

The `get_db()` dependency:

1. Creates a database session.
2. Provides the session to the API endpoint.
3. Closes the session after request processing.

Write operations use transaction commits. If a database operation fails before the transaction commits, the application performs a rollback.

## 7. Configuration

Database configuration is stored in the local `.env` file.

Required variables:

```env
POSTGRES_DB=productdb
POSTGRES_USER=productuser
POSTGRES_PASSWORD=<local-password>
```

Never commit `.env` or expose database credentials.

## 8. Running Locally

Activate the Python virtual environment:

```bash
source .venv/bin/activate
```

Start the PostgreSQL container if it is stopped:

```bash
sudo systemctl start docker

docker start product-db
```

Start the FastAPI application:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Swagger UI:

```text
http://localhost:8000/docs
```

## 9. Automated Testing

The API tests use an isolated in-memory SQLite database.

This prevents automated tests from modifying the development PostgreSQL database.

Run:

```bash
python -m pytest -v
```

Current test coverage includes:

- Health check
- Product retrieval
- Product creation
- Duplicate product validation
- PUT and PATCH operations
- Product deletion
- Request validation
- Inventory availability

Current result: 22 tests passing.
