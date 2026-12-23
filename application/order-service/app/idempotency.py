import hashlib
import json

from app.schemas import OrderCreate


def generate_request_hash(order_data: OrderCreate) -> str:
    payload = order_data.model_dump(mode="json")

    canonical_payload = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False
    )

    return hashlib.sha256(
        canonical_payload.encode("utf-8")
    ).hexdigest()
