# Docker and Docker Compose – Multi-Service Deployment

## 1. Overview

This document describes how the Product Service, Order Service and PostgreSQL database are containerized and managed using Docker Compose.

The objective is to establish a reproducible, resource-controlled application environment with persistent database storage, service health checks, controlled startup dependencies and database migration management.

### Technology Stack

- Docker Engine
- Docker Compose
- Python 3.12
- FastAPI
- Uvicorn
- SQLAlchemy
- Alembic
- PostgreSQL 17
- User-defined Docker bridge network

## 2. Application Architecture

```text
                         Host Machine
                              |
             +----------------+----------------+
             |                |                |
         localhost:8000  localhost:8001   localhost:5432
             |                |                |
      Product Service    Order Service     PostgreSQL
          FastAPI           FastAPI          common-db
             |                |                |
             |          Product API            |
             |          HTTP request           |
             |                |                |
             +----------------+----------------+
                              |
                       devops-network
                              |
                         common-db
                       PostgreSQL 17
                         /       \
                    productdb   orderdb
                         |
                  product-db-data
                    Docker Volume
```

The migration job is a separate, one-time Compose service:

```text
order-db-migrate
       |
       | Alembic upgrade head
       |
    orderdb
       |
       | Successful completion
       v
  order-service starts
```

### Components

| Component | Responsibility |
|---|---|
| common-db | Hosts Product and Order databases |
| Product Service | Exposes product catalogue and inventory APIs |
| Order Service | Handles order creation and order lifecycle |
| order-db-migrate | Applies Order Service database migrations |
| PostgreSQL | Persistent relational database |
| Docker Network | Enables container-to-container communication |
| Docker Volume | Persists PostgreSQL data |
| Docker Compose | Manages the multi-container application |

## 3. Docker Images and Application Containers

Both application services use Python 3.12 slim images.

### Common implementation decisions

- Use `python:3.12-slim` as the base image.
- Install application dependencies.
- Create a dedicated non-root application user.
- Copy application source into the image.
- Run Uvicorn as the main application process.
- Configure Docker HEALTHCHECK using the liveness endpoint.

### Non-root execution

Both application containers run as a dedicated user:

```dockerfile
USER appuser
```

Running as non-root reduces the potential impact of application-level compromise.

Additional hardening, such as dropping Linux capabilities and using a read-only filesystem, can be introduced later.

### Container ports

| Service | Container Port |
|---|---:|
| Product Service | 8000 |
| Order Service | 8001 |
| PostgreSQL | 5432 |

## 4. Application Health Checks

Both application services expose separate liveness and readiness endpoints.

| Endpoint | Purpose |
|---|---|
| `/health/live` | Checks whether the application process is responsive |
| `/health/ready` | Checks whether the application can access its database |

### Liveness

Returns HTTP 200 when the application responds successfully.

It does not depend on database availability.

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

### Docker HEALTHCHECK

The application Dockerfiles configure Docker HEALTHCHECK against `/health/live`.

Docker records the container health state as:

- Starting
- Healthy
- Unhealthy

Docker HEALTHCHECK reports health status. It does not automatically restart a container simply because it becomes unhealthy.

The readiness endpoint is available for future orchestration platforms such as Kubernetes, where readiness and liveness probes have separate operational purposes.

## 5. Docker Networking

A user-defined bridge network named `devops-network` is used.

All four Compose services connect to this network.

### Container-to-container communication

The services use Docker DNS names rather than dynamically assigned container IP addresses.

Product Service connects to PostgreSQL using:

```text
POSTGRES_HOST=common-db
POSTGRES_PORT=5432
```

Order Service connects to PostgreSQL using:

```text
POSTGRES_HOST=common-db
POSTGRES_PORT=5432
```

Order Service communicates with Product Service using:

```text
PRODUCT_SERVICE_URL=http://product-service:8000
```

Docker automatically resolves service names on a user-defined bridge network.

### Port publishing

The following host ports are published:

| Service | Host Binding |
|---|---|
| Product Service | `127.0.0.1:8000` |
| Order Service | `127.0.0.1:8001` |
| PostgreSQL | `127.0.0.1:5432` |

All ports are bound to the host loopback interface.

Container-to-container communication uses the Docker network and does not require host port publishing.

## 6. PostgreSQL Persistence

A named Docker volume is used:

```text
product-db-data
```

It is mounted at:

```text
/var/lib/postgresql/data
```

The PostgreSQL container hosts two separate databases:

- `productdb`
- `orderdb`

Each application owns its database and uses its own database roles.

### Why use a named volume?

Container filesystems are tied to container lifecycle.

If a PostgreSQL container is removed, data stored only in its writable container layer can be lost.

A named volume stores database data independently of the container.

### Persistence verification

The PostgreSQL container was recreated through Docker Compose, and existing product data remained available.

This verified that database data survived container replacement.

**Important:** Do not remove the persistent volume casually. Removing it can permanently delete both application databases.

## 7. Docker Compose Configuration

The root `docker-compose.yaml` defines the complete application deployment.

### Services

| Service | Image | Purpose |
|---|---|---|
| common-db | `postgres:17` | Shared PostgreSQL database |
| product-service | `product-service:v6` | Product API |
| order-db-migrate | `order-service:v4` | Order database migration job |
| order-service | `order-service:v4` | Order API |

### PostgreSQL service

Configuration includes:

- PostgreSQL 17 image.
- Environment variables loaded from the Product Service environment file.
- Host port `127.0.0.1:5432`.
- Persistent named volume.
- CPU limit: 0.5.
- Memory limit: 512 MB.
- Restart policy: `unless-stopped`.
- Dedicated health-check role.

### PostgreSQL health check

The health check executes a SQL query against both databases:

```yaml
healthcheck:
  test:
    - CMD-SHELL
    - >-
      psql -U healthcheck -d productdb -tAc 'SELECT 1' &&
      psql -U healthcheck -d orderdb -tAc 'SELECT 1'
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 10s
```

This verifies more than whether PostgreSQL accepts connections: it checks that both application databases can execute a simple query.

The `healthcheck` role has CONNECT permission on both databases and does not require application-table access.

**Provisioning limitation:** The health-check role was created manually in the current persistent database volume. Automated creation for a fresh volume is a follow-up task.

### Product Service

Configuration includes:

- Image: `product-service:v6`.
- Runtime environment file.
- PostgreSQL hostname override: `common-db`.
- Host port: `127.0.0.1:8000`.
- CPU limit: 0.5.
- Memory limit: 512 MB.
- Restart policy: `unless-stopped`.
- Startup dependency on healthy PostgreSQL.

### Order Service

Configuration includes:

- Image: `order-service:v4`.
- Runtime environment file: `.env`.
- PostgreSQL hostname override: `common-db`.
- Product Service URL: `http://product-service:8000`.
- Host port: `127.0.0.1:8001`.
- CPU limit: 0.5.
- Memory limit: 512 MB.
- Restart policy: `unless-stopped`.

Order Service depends on:

1. PostgreSQL becoming healthy.
2. Product Service becoming healthy.
3. The Order database migration job completing successfully.

### Order database migration service

The migration service uses the Order Service image:

```yaml
command: ["alembic", "upgrade", "head"]
```

It uses the separate migration environment file:

```yaml
env_file:
  - ./application/order-service/.env.migrate
```

The migration service:

- Runs Alembic database migrations.
- Uses the migration database identity `orderuser`.
- Does not run the API server.
- Uses `restart: "no"`.
- Exits after the migration command completes.

Order Service uses `depends_on` with:

```yaml
order-db-migrate:
  condition: service_completed_successfully
```

This prevents Order Service from starting until the migration job exits successfully.

### Runtime and migration credential separation

| Service | Database Identity | Environment File |
|---|---|---|
| Product Service | `productapp` | Product Service `.env` |
| Order Service | `orderapp` | Order Service `.env` |
| Order DB migration | `orderuser` | Order Service `.env.migrate` |
| PostgreSQL health check | `healthcheck` | Configured in PostgreSQL |

Runtime application identities have fewer privileges than the migration identity.

Environment files containing credentials are excluded from Git.

### External resources

The existing network and volume are declared as external resources:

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

Compose reuses these existing Docker resources instead of creating them.

It also means Compose does not manage their lifecycle.

## 8. Startup Dependencies and Migration Lifecycle

Compose uses health-based and completion-based dependencies.

The intended startup sequence is:

1. PostgreSQL starts.
2. PostgreSQL health check succeeds for both databases.
3. Product Service and the Order database migration job can start.
4. The migration job completes successfully.
5. Order Service starts after both Product Service is healthy and
   the migration job has completed successfully.

The migration job is not a continuously running service.

After successful execution, its container remains in the `Exited (0)` state.

### Re-running migrations

For the current local development workflow, explicitly recreate the migration job when a new migration needs to be applied:

```bash
docker compose up -d --force-recreate --no-deps order-db-migrate
```

Inspect the result:

```bash
docker compose ps -a order-db-migrate
docker compose logs order-db-migrate
```

Expected result after successful migration:

```text
Exited (0)
```

Do not rerun migrations unnecessarily during routine application restarts.

### Production deployment consideration

This local Compose workflow demonstrates migration execution and startup ordering.

It is not a complete zero-downtime deployment strategy.

Production deployments need controlled migration sequencing, backup and recovery procedures, failure handling, and backward-compatible schema changes. Expand-and-contract migrations are one approach to maintaining compatibility between application versions and database schemas.

## 9. Restart Policies

The long-running services use:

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

The migration job uses:

```yaml
restart: "no"
```

It should exit after completing its task.

Restart policies react to container process termination, not merely to an unhealthy health-check status.

## 10. Logging Configuration

The services use Docker's JSON logging driver.

```yaml
logging:
  driver: json-file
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

## 11. Resource Management

Resource limits are configured to control container consumption.

| Service | Memory | CPU |
|---|---:|---:|
| common-db | 512 MB | 0.5 CPU |
| Product Service | 512 MB | 0.5 CPU |
| Order Service | 512 MB | 0.5 CPU |
| Order DB migration | 256 MB | 0.5 CPU |

These limits help prevent individual containers from consuming excessive host resources.

## 12. Important Docker Compose Commands

| Command | Description |
|---|---|
| `docker compose config -q` | Validate Compose configuration |
| `docker compose up -d` | Create and start services |
| `docker compose ps` | Display service status |
| `docker compose ps -a` | Include exited containers |
| `docker compose logs` | Display service logs |
| `docker compose logs -f` | Follow logs continuously |
| `docker compose restart` | Restart services |
| `docker compose stop` | Stop services without removing containers |
| `docker compose start` | Start stopped containers |
| `docker compose down` | Stop and remove Compose containers and managed networks |
| `docker compose build` | Build configured images |

### Inspecting container configuration

```bash
docker compose ps -a
```

Inspect application health:

```bash
docker inspect "$(docker compose ps -q order-service)" \
  --format '{{json .State.Health}}'
```

Inspect PostgreSQL health:

```bash
docker inspect "$(docker compose ps -q common-db)" \
  --format '{{json .State.Health}}'
```

Inspect the Docker network:

```bash
docker network inspect devops-network
```

Inspect the persistent volume:

```bash
docker volume inspect product-db-data
```

## 13. Troubleshooting

### Scenario 1: Application cannot connect to PostgreSQL

Possible causes:

- PostgreSQL container is stopped.
- Incorrect database hostname.
- Containers are not connected to the same Docker network.
- Incorrect database credentials.
- PostgreSQL is not ready.
- Runtime role lacks required database permissions.

Useful commands:

```bash
docker compose ps -a
docker compose logs common-db
docker compose logs product-service
docker compose logs order-service
docker network inspect devops-network
```

### Scenario 2: PostgreSQL is unhealthy

Inspect health-check history:

```bash
docker inspect "$(docker compose ps -q common-db)" \
  --format '{{json .State.Health}}'
```

Test both database connections:

```bash
docker compose exec common-db sh -c \
  "psql -U healthcheck -d productdb -tAc 'SELECT 1' &&
   psql -U healthcheck -d orderdb -tAc 'SELECT 1'"
```

### Scenario 3: Order Service does not start

Check migration status:

```bash
docker compose ps -a order-db-migrate
docker compose logs order-db-migrate
```

A failed migration job exits with a non-zero status. Order Service will not satisfy its successful-completion dependency.

Check database connectivity and migration credentials before retrying.

### Scenario 4: Application container is unhealthy

Inspect health-check history:

```bash
docker inspect "$(docker compose ps -q order-service)" \
  --format '{{json .State.Health}}'
```

Check application logs:

```bash
docker compose logs order-service
```

### Scenario 5: Database data is missing

Check volume existence:

```bash
docker volume ls
docker volume inspect product-db-data
```

Verify product data:

```bash
docker compose exec common-db \
  psql -U productuser -d productdb \
  -c "SELECT * FROM products;"
```

Never remove persistent database volumes casually.

## 14. Important Operational Learnings

1. Containers and persistent storage have different lifecycles.
2. Named volumes preserve database data across container replacement.
3. User-defined bridge networks provide automatic DNS-based service discovery.
4. Docker port publishing is different from internal container networking.
5. Docker HEALTHCHECK detects and reports health but does not automatically restart unhealthy containers.
6. Docker restart policies react to process termination.
7. Compose `depends_on` with `service_healthy` provides health-based startup ordering.
8. `service_completed_successfully` supports one-time initialization and migration jobs.
9. Runtime and migration database identities should have separate privileges.
10. Database migrations must complete successfully before dependent application startup.
11. Resource limits help control container consumption.
12. Log rotation prevents unlimited growth of Docker-managed log files.
13. Docker Compose provides declarative management of multi-container applications.

## 15. Known Limitations and Future Improvements

The following improvements are planned for subsequent phases:

- Automate creation of the PostgreSQL health-check role for fresh database volumes.
- Refine default privileges so runtime roles cannot access migration metadata after fresh provisioning.
- Multi-stage Docker builds.
- Pin dependency and base image versions.
- Read-only container filesystems.
- Dropping unnecessary Linux capabilities.
- Improved secret management.
- Separate development and production configurations.
- Automated backup and restore procedures.
- Controlled migration deployment workflow.
- Kubernetes deployment and orchestration.

## 16. Container Security Hardening
1. Non-root execution.
2. Linux capabilities and why we drop all capabilities.
3. no-new-privileges.
4. Read-only root filesystem.
5. /tmp tmpfs configuration and its memory implications.
6. Verification commands and test results.
7. Limitations: writable mounts still exist, and read-only filesystems do not prevent network-based attacks or database misuse.
