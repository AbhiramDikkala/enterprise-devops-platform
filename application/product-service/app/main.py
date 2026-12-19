from fastapi import FastAPI
from fastapi import HTTPException
from pydantic import BaseModel, Field

class Product(BaseModel):
    product_id: int
    name: str
    description: str
    price: float = Field(gt=0)
    currency: str
    available_quantity: int = Field(ge=0)

app = FastAPI(title="Product Service")

products = [
    {
        "product_id": 101,
        "name": "Laptop",
        "description": "Business laptop",
        "price": 50000,
        "currency": "INR",
        "available_quantity": 15
    },
    {
        "product_id": 102,
        "name": "Monitor",
        "description": "27-inch monitor",
        "price": 18000,
        "currency": "INR",
        "available_quantity": 20
    },
    {
        "product_id": 103,
        "name": "Keyboard",
        "description": "Mechanical keyboard",
        "price": 3500,
        "currency": "INR",
        "available_quantity": 30
    }
]


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/api/v1/products")
def get_products():
    return products

@app.get("/api/v1/products/{product_id}")
def get_product(product_id: int):
    for product in products:
        if product["product_id"] == product_id:
            return product

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )

@app.post("/api/v1/products", status_code=201)
def create_product(product: Product):
    for existing_product in products:
        if existing_product["product_id"] == product.product_id:
            raise HTTPException(
                status_code=409,
                detail="Product already exists"
            )

    new_product = product.model_dump()
    products.append(new_product)

    return new_product
