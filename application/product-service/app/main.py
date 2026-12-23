from pydantic import BaseModel, Field, ConfigDict
from fastapi import FastAPI, HTTPException, Response, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.models import Product as ProductModel
from decimal import Decimal

class Product(BaseModel):
    product_id: int
    name: str
    description: str
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str
    available_quantity: int = Field(ge=0)

class ProductUpdate(BaseModel):
    name: str
    description: str
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    currency: str
    available_quantity: int = Field(ge=0)

class ProductPatch(BaseModel):
    name: str | None = None
    description: str | None = None
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    currency: str | None = None
    available_quantity: int | None = Field(default=None, ge=0)

class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    name: str
    description: str
    price: Decimal
    currency: str
    available_quantity: int

app = FastAPI(title="Product Service")


@app.get("/health/live")
def liveness_check():
    return {
        "status": "alive"
    }


@app.get("/health/ready")
def readiness_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected"
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable"
        )

@app.get(
    "/api/v1/products",
    response_model=list[ProductResponse]
)
def get_products(db: Session = Depends(get_db)):
    return db.query(ProductModel).all()


@app.get(
    "/api/v1/products/{product_id}",
    response_model=ProductResponse
)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(ProductModel).filter(
        ProductModel.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return product

@app.post(
    "/api/v1/products",
    response_model=ProductResponse,
    status_code=201
)
def create_product(product: Product, db: Session = Depends(get_db)):
    existing_product = db.query(ProductModel).filter(
        ProductModel.product_id == product.product_id
    ).first()

    if existing_product:
        raise HTTPException(
            status_code=409,
            detail="Product already exists"
        )

    new_product = ProductModel(**product.model_dump())

    db.add(new_product)

    try:
      db.commit()
      db.refresh(new_product)
    except Exception:
      db.rollback()
      raise

    return new_product

@app.put(
    "/api/v1/products/{product_id}",
    response_model=ProductResponse
)
def update_product(
    product_id: int,
    product: ProductUpdate,
    db: Session = Depends(get_db)
):
    existing_product = db.query(ProductModel).filter(
        ProductModel.product_id == product_id
    ).first()

    if existing_product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    for field, value in product.model_dump().items():
        setattr(existing_product, field, value)

    try:
      db.commit()
      db.refresh(existing_product)
    except Exception:
      db.rollback()
      raise

    return existing_product

@app.patch(
    "/api/v1/products/{product_id}",
    response_model=ProductResponse
)
def patch_product(
    product_id: int,
    product: ProductPatch,
    db: Session = Depends(get_db)
):
    existing_product = db.query(ProductModel).filter(
        ProductModel.product_id == product_id
    ).first()

    if existing_product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    update_data = product.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if value is None:
            raise HTTPException(
                status_code=422,
                detail=f"{field} cannot be null"
            )

        setattr(existing_product, field, value)

    try:
      db.commit()
      db.refresh(existing_product)
    except Exception:
      db.rollback()
      raise
    return existing_product

@app.delete("/api/v1/products/{product_id}", status_code=204)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db)
):
    product = db.query(ProductModel).filter(
        ProductModel.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    db.delete(product)
    try:
      db.commit()
    except Exception:
      db.rollback()
      raise
    return Response(status_code=204)

@app.get("/api/v1/products/{product_id}/availability")
def check_product_availability(
    product_id: int,
    db: Session = Depends(get_db)
):
    product = db.query(ProductModel).filter(
        ProductModel.product_id == product_id
    ).first()

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found"
        )

    return {
        "product_id": product_id,
        "available": product.available_quantity > 0,
        "available_quantity": product.available_quantity
    }
