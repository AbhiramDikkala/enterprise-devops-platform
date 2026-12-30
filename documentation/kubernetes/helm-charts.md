# Helm Charts and Release Management

## 1. Objective

Introduce Helm as the package manager and deployment management mechanism for application workloads in the Enterprise DevOps Platform.

Helm provides reusable, configurable Kubernetes charts and manages application release history, upgrades and rollbacks.

## 2. Architecture

The platform uses two independent Helm application charts:

- Product Service
- Order Service

Each chart manages its own Deployment, Service and application configuration.

The Product Service chart owns the shared `common-config` ConfigMap. Order Service consumes this ConfigMap indirectly through its own application configuration and does not manage it.

PostgreSQL remains independently managed through Kubernetes manifests.

## 3. Repository Structure

- `charts/product-service/`
- `charts/order-service/`
- `documentation/kubernetes/helm-charts.md`

Each chart contains:

- `Chart.yaml`: chart metadata and versions.
- `values.yaml`: default configuration.
- `values.schema.json`: configuration validation.
- `templates/`: Kubernetes resource templates.
- `_helpers.tpl`: reusable template definitions.

## 4. Chart Configuration and Validation

Chart values support configurable:

- Replica counts.
- Container images and pull policies.
- Service configuration.
- Database connection configuration references.
- Resource requests and limits.
- Health probes.
- Security contexts.
- Pod annotations.

JSON schemas validate chart configuration and reject invalid values.

Validation commands:

```bash
helm lint charts/product-service
helm lint charts/order-service

helm template product-service charts/product-service
helm template order-service charts/order-service
```

Server-side dry-run validates rendered resources against the Kubernetes API without persisting changes.

## 5. Helm Release Management

Existing Kubernetes application resources were adopted by Helm.

Releases:

- `product-service`
- `order-service`

Namespace: `devops-platform`

Important commands:

```bash
helm list -n devops-platform
helm status product-service -n devops-platform
helm history product-service -n devops-platform

helm get values product-service -n devops-platform --all
helm get manifest product-service -n devops-platform
```

## 6. Upgrade and Rollback

Helm upgrades create new release revisions.

Example:

```bash
helm upgrade product-service charts/product-service \
  -n devops-platform \
  --set replicaCount=2 \
  --wait \
  --timeout 120s
```

Rollback:

```bash
helm rollback product-service 1 \
  -n devops-platform \
  --wait \
  --timeout 120s
```

Rollback creates a new release revision using the configuration from the selected historical revision.

Helm rollback does not automatically reverse database migrations or external side effects.

## 7. ConfigMap Checksum Rollouts

A SHA-256 checksum of the rendered ConfigMap is included in the Pod template annotations.

```yaml
checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum | quote }}
```

When ConfigMap content changes:

1. Helm renders a new ConfigMap.
2. The checksum changes.
3. The Deployment Pod template changes.
4. Kubernetes creates a new ReplicaSet.
5. New Pods are created and old Pods are replaced according to the Deployment strategy.

This is particularly useful when configuration is injected through environment variables, which do not automatically update in running containers.

## 8. Chart Packaging

Charts can be packaged into versioned archives:

```bash
helm package charts/product-service
helm package charts/order-service
```

Generated archives can be distributed through Helm repositories or OCI registries.

## 9. Resource Ownership

Helm manages:

- Product Deployment, Service and common ConfigMap.
- Order Deployment, Service and order-specific ConfigMap.

PostgreSQL remains independently managed:

- StatefulSet.
- Headless and ClusterIP Services.
- PersistentVolumeClaim.
- Database migration Jobs.
- Database Secrets.

Avoid managing the same Kubernetes resource through both Helm and independently applied manifests.

## 10. Operational Considerations

- Validate charts before upgrades.
- Use immutable image digests for production deployments.
- Avoid storing credentials in Helm values or chart packages.
- Use backward-compatible database migrations.
- Understand immutable Kubernetes resource fields.
- Review release history before rollback.
- Preserve PostgreSQL PVCs and backup data.
- Treat Helm as a release manager, not a continuous reconciliation controller.

## 11. Limitations and Future Improvements

Potential improvements include:

- Chart dependency management.
- OCI chart distribution.
- Automated chart validation in CI/CD.
- GitOps integration through Argo CD.
- Automated image updates and release promotion.
- Production-grade chart tests and policy enforcement.
