# Docker and Docker Compose – Product Service Deployment

## 1. Overview

This document describes how the Product Service and PostgreSQL database are containerized and managed using Docker and Docker Compose.

The objective is to establish a reproducible, resource-controlled, and persistent containerized application environment.

### Technology Stack

- Docker Engine
- Docker Compose
- Python 3.12
- FastAPI
- Uvicorn
- SQLAlchemy
- PostgreSQL 17
- User-defined Docker bridge network

## 2. Application Architecture

```text
                   Host Machine
                        |
                 localhost:8000
                        |
                Product Service
                   FastAPI
                        |
                  devops-network
                        |
                  product-db
                  PostgreSQL 17
                        |
                 product-db-data
                  Docker Volume
```

### Components

| Component | Responsibility |
|---|---|
| Product Service | Exposes REST APIs for product operations |
| Uvicorn | ASGI server that runs the FastAPI application |
| FastAPI | API framework and request handling |
| SQLAlchemy | Database connectivity and ORM |
| PostgreSQL | Persistent relational database |
| Docker Network | Enables communication between containers |
| Docker Volume | Persists database data independently of containers |
| Docker Compose | Manages the multi-container application |

## 3. Product Service Dockerfile

The Dockerfile defines how the Product Service image is built.

Important implementation decisions:

- Uses `python:3.12-slim` as the base image.
- Creates a dedicated non-root user.
- Installs runtime dependencies.
- Copies application files into the image.
- Runs Uvicorn as the container's main process.
- Configures a Docker health check.

### Non-root execution

The application runs using:

```dockerfile
USER appuser
```

Running containers as non-root reduces the potential impact of application-level compromise.

This is an initial security-hardening measure. Additional controls such as dropping Linux capabilities and using a read-only filesystem can be introduced later.

### Docker HEALTHCHECK

```dockerfile
HEALTHCHECK --interval=30s \
            --timeout=5s \
            --start-period=10s \
            --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=3)"
```

Docker periodically executes this command inside the container.

The health check uses Python's built-in `urllib` module, avoiding the need to install curl in the slim image.

### Application startup

```dockerfile
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

The exec form of CMD allows Uvicorn to run as the main container process and receive termination signals directly.

## 4. Application Health Endpoints

Two separate health endpoints are implemented.

| Endpoint | Purpose |
|---|---|
| `/health/live` | Checks whether the application process is responsive |
| `/health/ready` | Checks whether the application can access PostgreSQL |

### Liveness

Returns HTTP 200 when the application responds successfully.

It does not depend on PostgreSQL availability.

### Readiness

Executes:

```sql
SELECT 1;
```

through SQLAlchemy.

| Scenario | HTTP Response |
|---|---|
| Database available | 200 OK |
| Database unavailable | 503 Service Unavailable |

### Important distinction

Docker HEALTHCHECK monitors application liveness.

It records container health as:

- Starting
- Healthy
- Unhealthy

Docker does not automatically restart a container simply because its health status becomes unhealthy.

Kubernetes will later use separate liveness, readiness and startup probes to manage application health.

## 5. Docker Networking

A user-defined bridge network named `devops-network` is used.

```bash
docker network create devops-network
```

Both containers connect to this network.

### Container-to-container communication

Product Service connects to PostgreSQL using:

```text
POSTGRES_HOST=product-db
POSTGRES_PORT=5432
```

Docker provides automatic DNS resolution for container names on user-defined bridge networks.

Therefore, Product Service does not need to know PostgreSQL's dynamically assigned container IP address.

### Port publishing

Product Service:

```text
127.0.0.1:8000 -> container:8000
```

PostgreSQL:

```text
127.0.0.1:5432 -> container:5432
```

Both services are published only on the host's loopback interface.

Container-to-container communication uses the Docker network and does not require PostgreSQL's host port mapping.

## 6. PostgreSQL Persistence

A named Docker volume is used:

```text
product-db-data
```

It is mounted at:

```text
/var/lib/postgresql/data
```

### Why use a named volume?

Container filesystems are tied to container lifecycle.

If a PostgreSQL container is removed, data stored only in its writable container layer can be lost.

A named volume stores database data independently of the container.

### Persistence verification

The existing PostgreSQL container was removed and recreated through Docker Compose.

The original product record remained available:

| Product ID | Name | Price | Currency |
|---|---|---:|---|
| 101 | ThinkPad Laptop | 75000 | INR |

This verified that database data survived container replacement.

## 7. Docker Compose Configuration

The `docker-compose.yaml` file defines the Product Service and PostgreSQL deployment.

### Services

Two services are defined:

- `product-db`
- `product-service`

### PostgreSQL service

Configuration includes:

- Image: `postgres:17`
- Environment variables loaded from `.env`
- Host port: `127.0.0.1:5432`
- Persistent named volume
- CPU limit: 0.5
- Memory limit: 512 MB
- Health check using `pg_isready`
- Restart policy: `unless-stopped`

### Product Service

Configuration includes:

- Image: `product-service:v5`
- Environment variables loaded from `.env`
- PostgreSQL hostname override: `product-db`
- Host port: `127.0.0.1:8000`
- CPU limit: 0.5
- Memory limit: 512 MB
- Docker health check
- Restart policy: `unless-stopped`

### Startup dependency

```yaml
depends_on:
  product-db:
    condition: service_healthy
```

This ensures that Compose waits for PostgreSQL to pass its health check before starting Product Service.

It checks database readiness during startup, but does not continuously enforce dependency health after startup.

### External resources

The existing network and volume are declared as external resources.

```yaml
networks:
  devops-network:
    external: true
    name: devops-network

volumes:
  product-db-data:
    external: true
    name: product-db-data
```

This allows Compose to reuse existing Docker resources instead of creating new ones.

It also means Compose does not manage the lifecycle of these external resources.

## 8. Restart Policies

Both services use:

```yaml
restart: unless-stopped
```

Behaviour:

| Scenario | Expected Behaviour |
|---|---|
| Container exits unexpectedly | Docker attempts restart |
| Docker daemon restarts | Container can restart |
| Container manually stopped | Remains stopped |
| Container manually started | Runs normally |

Restart policies react to container process termination, not merely to an unhealthy health-check status.

## 9. Logging Configuration

Both services use Docker's JSON logging driver.

```yaml
logging:
  driver: "json-file"
  options:
    max-size: "10m"
    max-file: "3"
```

Configuration:

| Parameter | Value |
|---|---|
| Logging driver | json-file |
| Maximum file size | 10 MB |
| Maximum retained files | 3 |

This limits Docker-managed container log storage to approximately 30 MB per container.

It does not control application logs written directly to files inside the container.

## 10. Resource Management

Resource limits are configured for both services.

| Service | Memory | CPU |
|---|---:|---:|
| Product Service | 512 MB | 0.5 CPU |
| PostgreSQL | 512 MB | 0.5 CPU |

These limits help prevent individual containers from consuming excessive host resources.

## 11. Important Docker Compose Commands

| Command | Description |
|---|---|
| `docker compose config` | Validate and render Compose configuration |
| `docker compose up -d` | Create and start services |
| `docker compose ps` | Display service status |
| `docker compose logs` | Display service logs |
| `docker compose logs -f` | Follow logs continuously |
| `docker compose restart` | Restart services |
| `docker compose stop` | Stop services without removing containers |
| `docker compose start` | Start stopped services |
| `docker compose down` | Stop and remove Compose containers and managed networks |
| `docker compose build` | Build configured images |

### Inspecting container configuration

```bash
docker inspect product-service
```

Check health status:

```bash
docker inspect product-service \
  --format '{{json .State.Health}}'
```

Check restart policy:

```bash
docker inspect product-service \
  --format '{{.HostConfig.RestartPolicy.Name}}'
```

Check logging configuration:

```bash
docker inspect product-service \
  --format '{{json .HostConfig.LogConfig}}'
```

## 12. Troubleshooting

### Scenario 1: Product Service cannot connect to PostgreSQL

Possible causes:

- PostgreSQL container is stopped.
- Incorrect database hostname.
- Containers are not connected to the same Docker network.
- Incorrect credentials.
- PostgreSQL is not ready.

Useful commands:

```bash
docker compose ps
docker compose logs product-db
docker compose logs product-service
docker network inspect devops-network
```

### Scenario 2: Container is unhealthy

Inspect health-check history:

```bash
docker inspect product-service \
  --format '{{json .State.Health}}'
```

Check application logs:

```bash
docker compose logs product-service
```

### Scenario 3: Database data is missing

Check volume existence:

```bash
docker volume ls
```

Inspect volume:

```bash
docker volume inspect product-db-data
```

Verify database contents:

```bash
docker exec product-db \
  psql -U productuser -d productdb \
  -c "SELECT * FROM products;"
```

Never remove persistent database volumes casually.

## 13. Important Operational Learnings

1. Containers and persistent storage have different lifecycles.
2. Named volumes preserve database data across container replacement.
3. User-defined bridge networks provide automatic DNS-based container discovery.
4. Docker port publishing is different from internal container networking.
5. Docker HEALTHCHECK detects and reports health but does not automatically restart unhealthy containers.
6. Docker restart policies react to process termination.
7. Compose `depends_on` with `service_healthy` provides health-based startup ordering.
8. Resource limits help control container consumption.
9. Log rotation prevents unlimited growth of Docker-managed log files.
10. Docker Compose provides declarative management of multi-container applications.

## 14. Future Improvements

The following improvements are planned for subsequent phases:

- Multi-stage Docker builds.
- Pinning dependency and base image versions.
- Read-only container filesystem.
- Dropping unnecessary Linux capabilities.
- Docker secrets and improved secret management.
- Separate development and production configurations.
- Additional application services.
- Kubernetes deployment and orchestration.
