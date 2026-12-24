# PostgreSQL Access Control and Application Role Isolation

## 1. Objective

Separate PostgreSQL administrative access from application access by introducing dedicated database roles with least-privilege permissions.

Initially, Product Service connected to PostgreSQL using `productuser`, which had superuser privileges.

This presented a security risk because a compromised application credential could potentially provide unrestricted access to the PostgreSQL cluster.

The solution was to introduce a dedicated application role named `productapp`.

## 2. PostgreSQL Architecture

The local environment uses one PostgreSQL 17 server running inside a Docker container.

```text
PostgreSQL Server
│
├── Administrative Role
│   └── productuser (Superuser)
│
├── Application Roles
│   ├── productapp
│   └── orderuser
│
├── Database: postgres
│
└── Database: productdb
    └── Schema: public
        └── Table: products
```

The `postgres` database is a default utility database. It is not a special administrative control database.

PostgreSQL cluster-level objects, including roles and databases, are managed through SQL commands executed using a database connection.

## 3. PostgreSQL Security Concepts

| Concept | Description |
|---|---|
| PostgreSQL server/cluster | Manages databases, roles and connections |
| Database | Logical database containing schemas and database objects |
| Schema | Namespace for organizing tables, views, sequences and other objects |
| Role | Identity or permission group |
| PUBLIC | Special predefined group that implicitly includes all roles |
| Privilege | Permission to perform an operation on a database object |

### PUBLIC privileges

PostgreSQL's PUBLIC group applies to all roles.

Default database privileges commonly include CONNECT and TEMPORARY for PUBLIC.

Consequently, creating a restricted application role does not automatically prevent it from connecting to other databases.

We explicitly revoked these broad privileges where appropriate and granted the required access to application roles.

## 4. Dedicated Application Role

Created the Product Service application role:

```sql
CREATE ROLE productapp WITH LOGIN;
```

Set its password interactively:

```sql
\password productapp
```

Verified role attributes:

```sql
SELECT
    rolname,
    rolcanlogin,
    rolsuper,
    rolcreatedb,
    rolcreaterole
FROM pg_roles
WHERE rolname = 'productapp';
```

Expected configuration:

| Attribute | Value |
|---|---|
| Login | true |
| Superuser | false |
| Create database | false |
| Create roles | false |

## 5. Database and Schema Permissions

Removed broad PUBLIC access from the administrative database:

```sql
REVOKE CONNECT, TEMPORARY
ON DATABASE postgres FROM PUBLIC;
```

Removed PUBLIC access from the Product Service database:

```sql
REVOKE CONNECT, TEMPORARY
ON DATABASE productdb FROM PUBLIC;
```

Granted explicit database connection access:

```sql
GRANT CONNECT
ON DATABASE productdb TO productapp;
```

Connected to the Product Service database:

```sql
\c productdb
```

Granted schema access:

```sql
GRANT USAGE
ON SCHEMA public TO productapp;
```

Granted CRUD permissions on existing tables:

```sql
GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public
TO productapp;
```

Granted sequence permissions:

```sql
GRANT USAGE, SELECT
ON ALL SEQUENCES IN SCHEMA public
TO productapp;
```

## 6. Default Privileges

Existing object permissions do not automatically apply to future objects.

Configured default privileges for objects created by `productuser`:

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE productuser
IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLES TO productapp;
```

For future sequences:

```sql
ALTER DEFAULT PRIVILEGES FOR ROLE productuser
IN SCHEMA public
GRANT USAGE, SELECT
ON SEQUENCES TO productapp;
```

These default privileges apply only to future objects created by the specified role in the specified schema.

If migrations create objects under another role, that role's default privileges must also be configured.

## 7. Permission Verification

Checked table permissions:

```sql
\dp public.products
```

Checked sequence permissions:

```sql
\dp
```

Verified effective database access:

```sql
SELECT
    has_database_privilege(
        'productapp', 'postgres', 'CONNECT'
    ) AS postgres_access,
    has_database_privilege(
        'productapp', 'productdb', 'CONNECT'
    ) AS productdb_access;
```

Expected:

| Database | Access |
|---|---|
| postgres | false |
| productdb | true |

Connected using the application role:

```bash
docker exec -it product-db \
  psql -U productapp -d productdb
```

Verified access to existing product data:

```sql
SELECT * FROM products;
```

The existing product record was successfully retrieved.

## 8. Application Credential Migration

Updated the Product Service `.env` configuration:

```env
POSTGRES_USER=productapp
POSTGRES_PASSWORD=<application-role-password>
POSTGRES_DB=productdb
```

The password remains local and is excluded from Git.

Restarted the Compose stack:

```bash
docker compose down
docker compose up -d
```

Verified service health and API functionality:

```bash
docker compose ps

curl http://localhost:8000/health/ready

curl http://localhost:8000/api/v1/products
```

The application successfully connected using the restricted role.

No database recreation or persistent-volume deletion was required.

## 9. Security Decisions

1. Administrative credentials must not be used by application services.
2. Each microservice should have a dedicated database identity.
3. Application roles should receive only the permissions required for their operations.
4. PUBLIC privileges must be reviewed when implementing database isolation.
5. Existing and future database objects require appropriate privilege configuration.
6. Application passwords must not be committed to source control.
7. Database migrations should use a controlled migration identity rather than unnecessarily granting administrative privileges to runtime applications.

## 10. Outcome

Product Service now connects to PostgreSQL using `productapp` instead of the administrative `productuser`.

The migration preserved existing database contents and volumes.

This establishes the initial least-privilege access model for the Enterprise DevOps Platform.

## 11. Order Service Database Role Isolation

Order Service uses a separate PostgreSQL database named `orderdb`.

Three dedicated identities are used for different responsibilities.

| Role | Responsibility |
|---|---|
| productuser | Product Service database ownership and migrations |
| orderuser | Order Service schema migrations |
| orderapp | Order Service runtime operations |
| healthcheck | PostgreSQL health checks |

### Migration role

The migration role is a dedicated login identity:

```sql
CREATE ROLE orderuser LOGIN;
```

The `orderuser` role owns the Order Service database and its migration-managed objects.

Alembic uses this identity to execute:

```bash
alembic upgrade head
```

### Runtime role

The Order Service runtime role is:

```sql
CREATE ROLE orderapp LOGIN;
```

It is deliberately separated from the migration identity.

The runtime role receives database connectivity:

```sql
GRANT CONNECT ON DATABASE orderdb TO orderapp;
```

After connecting to `orderdb`:

```sql
GRANT USAGE ON SCHEMA public TO orderapp;

GRANT SELECT, INSERT, UPDATE, DELETE
ON ALL TABLES IN SCHEMA public
TO orderapp;

GRANT USAGE, SELECT
ON ALL SEQUENCES IN SCHEMA public
TO orderapp;
```

Default privileges are configured for future objects created by `orderuser`:

```sql
ALTER DEFAULT PRIVILEGES
FOR ROLE orderuser
IN SCHEMA public
GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLES TO orderapp;

ALTER DEFAULT PRIVILEGES
FOR ROLE orderuser
IN SCHEMA public
GRANT USAGE, SELECT
ON SEQUENCES TO orderapp;
```

### Restricting migration metadata access

The application does not need to modify Alembic's migration tracking table.

Removed its explicit privileges:

```sql
REVOKE ALL PRIVILEGES
ON TABLE public.alembic_version
FROM orderapp;
```

Verified the runtime permissions:

```sql
SELECT
    table_name,
    grantee,
    string_agg(privilege_type, ', ' ORDER BY privilege_type)
        AS privileges
FROM information_schema.role_table_grants
WHERE table_schema = 'public'
  AND grantee = 'orderapp'
GROUP BY table_name, grantee
ORDER BY table_name;
```

Expected business-table access:

| Table | Runtime permissions |
|---|---|
| orders | SELECT, INSERT, UPDATE, DELETE |
| order_items | SELECT, INSERT, UPDATE, DELETE |
| idempotency_records | SELECT, INSERT, UPDATE, DELETE |
| alembic_version | No access |

### Default Privilege Consideration

The current default privilege rule grants runtime CRUD permissions on
future tables created by `orderuser`. This can also apply to
Alembic's `alembic_version` table during a fresh database bootstrap.

The explicit revocation on the existing `alembic_version` table
protects the current database, but does not guarantee the same
permissions on a newly initialized database.

**Follow-up:** Refine default privileges so migration metadata does
not receive runtime application permissions during fresh provisioning.



## 12. Dedicated PostgreSQL Health-check Role

Created a dedicated role for PostgreSQL health checks:

```sql
CREATE ROLE healthcheck LOGIN;

GRANT CONNECT ON DATABASE productdb, orderdb
TO healthcheck;
```

The role does not require access to application schemas or tables.

Verified role attributes:

```sql
SELECT
    rolname,
    rolcanlogin,
    rolsuper,
    rolcreatedb,
    rolcreaterole
FROM pg_roles
WHERE rolname = 'healthcheck';
```

Verified database connectivity permissions:

```sql
SELECT
    datname,
    has_database_privilege(
        'healthcheck', datname, 'CONNECT'
    ) AS can_connect
FROM pg_database
WHERE datname IN ('productdb', 'orderdb');
```

Tested connections:

```bash
docker compose exec common-db \
  psql -U healthcheck -d productdb -tAc "SELECT 1"

docker compose exec common-db \
  psql -U healthcheck -d orderdb -tAc "SELECT 1"
```

Both commands successfully returned `1`.

## 13. Credential Separation

Order Service uses two separate environment files:

- `.env` — runtime credentials for `orderapp`.
- `.env.migrate` — migration credentials for `orderuser`.

Both files are excluded from Git and have restricted local file permissions.

The Compose services reference their respective files:

```yaml
order-service:
  env_file:
    - ./application/order-service/.env

order-db-migrate:
  env_file:
    - ./application/order-service/.env.migrate
```

Passwords must never be committed to source control or exposed in logs.

## 14. Security Outcome

The database access model now separates four responsibilities:

1. Product Service database ownership and migrations.
2. Product Service runtime operations.
3. Order Service schema migrations and runtime operations.
4. PostgreSQL health monitoring.

In the current database, the Order Service runtime identity has no
privileges on Alembic migration metadata. Fresh-database provisioning
still requires the default-privilege refinement described above.

The health-check identity can connect to both application databases without requiring superuser privileges or application-table access.

This reduces the privileges available to individual services and establishes a foundation for production-oriented database security.
