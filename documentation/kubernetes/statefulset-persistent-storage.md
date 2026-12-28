# PostgreSQL StatefulSet and Persistent Storage

## 1. Objective

Migrate PostgreSQL from a Kubernetes Deployment using ephemeral `emptyDir` storage to a StatefulSet backed by PersistentVolumeClaim (PVC) storage.

The migration preserves existing databases, roles, application records, and Alembic migration versions.

## 2. Previous Architecture

The original PostgreSQL Deployment used:

- Deployment: `commondb`
- Image: `postgres:17`
- Storage: `emptyDir`
- Service: `commondb` (ClusterIP)

The `emptyDir` volume existed only for the lifetime of the Pod. If the Pod was replaced, its database files could be lost.

## 3. New Architecture

PostgreSQL now runs as a StatefulSet.

Components:

- StatefulSet: `commondb`
- Pod: `commondb-0`
- Image: `postgres:17`
- Headless Service: `commondb-headless`
- Existing ClusterIP Service: `commondb`
- PVC: `postgres-data-commondb-0`
- StorageClass: `standard`
- Requested storage: 5Gi
- Access mode: ReadWriteOnce

The existing ClusterIP Service was retained, so application connection strings did not need to change.

### Storage flow

Client applications connect through the `commondb` ClusterIP Service.

The Service routes traffic to the PostgreSQL Pod managed by the StatefulSet. PostgreSQL stores its database files on the PVC-backed PersistentVolume rather than ephemeral Pod storage.

## 4. Why StatefulSet?

StatefulSets are designed for workloads requiring stable identity and persistent storage.

Important characteristics:

- Stable Pod identity: `commondb-0`.
- Stable network identity through the Headless Service.
- PersistentVolumeClaim association with the StatefulSet Pod.
- Replacement Pods reuse their existing PVC.
- Predictable Pod naming and lifecycle.

A StatefulSet does not automatically provide database replication or high availability. This deployment uses a single PostgreSQL replica.

## 5. Backup Before Migration

A full logical backup was created before the migration.

Backup location:

`~/backups/enterprise-devops-platform/postgres-full-backup.sql`

Command:

```bash
kubectl exec deployment/commondb -n devops-platform -- \
  sh -c 'pg_dumpall -U "$POSTGRES_USER"' \
  > ~/backups/enterprise-devops-platform/postgres-full-backup.sql
