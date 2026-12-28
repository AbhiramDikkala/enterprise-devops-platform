# Kubernetes Database Security and Access Control

## 1. Overview

Configured PostgreSQL database access for Product Service and Order Service using separate runtime and migration accounts.

The objective is to follow the principle of least privilege and prevent application services from using database administrative accounts.

## 2. Database Role Design

| Database | Runtime Role | Migration Role |
|---|---|---|
| productdb | productruntime | productuser |
| orderdb | orderapp | orderuser |

- Runtime roles are used by application services.
- Migration roles own database schemas and execute Alembic migrations.
- PostgreSQL bootstrap account remains reserved for administrative operations.

## 3. Runtime Permissions

Runtime roles receive:

- CONNECT on their respective databases.
- USAGE on the public schema.
- SELECT, INSERT, UPDATE and DELETE on application tables.
- USAGE and SELECT on required sequences.

Runtime roles do not have superuser, database creation, role creation, replication or bypass-RLS privileges.

## 4. Default Privileges

Configured PostgreSQL default privileges for migration-owner roles.

Future tables and sequences created by migrations automatically receive the required runtime permissions.

This avoids manually granting permissions after every schema migration.

## 5. Kubernetes Secret Management

Separate Kubernetes Secrets are maintained for:

- Database bootstrap configuration.
- Application runtime credentials.
- Database migration credentials.

Application Deployments consume runtime credentials through Secret references.

Passwords are not embedded in application images or Kubernetes Deployment manifests.

## 6. Verification

Verified:

- Runtime roles have no superuser privileges.
- Product Service connects as `productruntime`.
- Order Service connects as `orderapp`.
- Both applications successfully connect to their respective databases.
- Product API successfully retrieves existing database records.
- Runtime permissions are separated from migration ownership.

## 7. Security Design Decisions

1. Applications must not connect using PostgreSQL bootstrap superuser accounts.
2. Database migrations and application runtime operations use separate roles.
3. Runtime roles receive only the permissions needed by their applications.
4. Kubernetes Secrets are used to inject database credentials.
5. Database persistence and StatefulSet configuration will be addressed in the next implementation milestone.

## 8. Future Improvements

- Configure dedicated PostgreSQL health-check credentials.
- Implement PostgreSQL StatefulSet with PersistentVolumeClaim.
- Configure backup and restore procedures.
- Review Secret encryption at rest and external secret management.
- Validate default privileges after future schema migrations.
