import httpx


def create_product_http_client(base_url: str) -> httpx.Client:
    return httpx.Client(
        base_url=base_url,
        timeout=httpx.Timeout(
            5.0,
            connect=2.0
        ),
        limits=httpx.Limits(
            max_connections=20,
            max_keepalive_connections=10
        )
    )


def get_product(
    client: httpx.Client,
    product_id: int
) -> dict:
    response = client.get(
        f"/api/v1/products/{product_id}"
    )

    response.raise_for_status()

    return response.json()
