from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, Response

class Product(BaseModel):
    product_id: int
    name: str
    description: str
    price: float = Field(gt=0)
    currency: str
    available_quantity: int = Field(ge=0)

class ProductUpdate(BaseModel):
    name: str
    description: str
    price: float = Field(gt=0)
    currency: str
    available_quantity: int = Field(ge=0)

class ProductPatch(BaseModel):
    name: str | None = None
    description: str | None = None
    price: float | None = Field(default=None, gt=0)
    currency: str | None = None
    available_quantity: int | None = Field(default=None, ge=0)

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


@app.put("/api/v1/products/{product_id}")
def update_product(product_id: int, product: ProductUpdate):
    for index, existing_product in enumerate(products):
        if existing_product["product_id"] == product_id:
            updated_product = {
                "product_id": product_id,
                **product.model_dump()
            }

            products[index] = updated_product
            return updated_product

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )

@app.patch("/api/v1/products/{product_id}")
def patch_product(product_id: int, product: ProductPatch):
    for existing_product in products:
        if existing_product["product_id"] == product_id:

            update_data = product.model_dump(exclude_unset=True)

            for field, value in update_data.items():
                if value is None:
                    raise HTTPException(
                        status_code=422,
                        detail=f"{field} cannot be null"
                    )

            existing_product.update(update_data)

            return existing_product

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )

@app.delete("/api/v1/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    for index, product in enumerate(products):
        if product["product_id"] == product_id:
            products.pop(index)
            return Response(status_code=204)

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )

@app.get("/api/v1/products/{product_id}/availability")
def check_product_availability(product_id: int):
    for product in products:
        if product["product_id"] == product_id:
            return {
                "product_id": product_id,
                "available": product["available_quantity"] > 0,
                "available_quantity": product["available_quantity"]
            }

    raise HTTPException(
        status_code=404,
        detail="Product not found"
    )
