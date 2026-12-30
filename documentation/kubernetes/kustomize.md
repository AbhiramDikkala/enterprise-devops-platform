# Kustomize — Kubernetes Configuration Management

## 1. Overview

Kustomize is a Kubernetes configuration management tool that allows us to customize Kubernetes manifests without modifying the original resource files.

It uses a declarative approach to manage environment-specific configurations through:

- Base resources
- Overlays
- Transformers
- Patches
- ConfigMap and Secret generators

Kustomize is integrated into `kubectl`, so no separate installation is required.

### Key commands

| Command | Purpose |
|---|---|
| `kubectl kustomize <directory>` | Render Kustomize manifests |
| `kubectl apply -k <directory>` | Apply rendered resources |
| `kubectl diff -k <directory>` | Compare desired and live resources |
| `kubectl delete -k <directory>` | Delete resources defined by the Kustomization |

Kustomize renders the final YAML configuration. Kubernetes API Server receives and manages the resulting resources.

## 2. Base and Overlay Architecture

Kustomize supports separating common resource definitions from environment-specific customizations.

### Base

The base contains common Kubernetes resource definitions.

It defines the default configuration without environment-specific modifications.

### Overlay

An overlay references a base and applies environment-specific changes.

For example:

- Local environment: Local resource settings and metadata.
- Development environment: Development-specific configuration.
- Production environment: Production-specific resource configuration.

The same base can be reused by multiple overlays without duplicating resource definitions.

## 3. Project Implementation

For the Enterprise DevOps Platform, Kustomize manages PostgreSQL Kubernetes resources.

### Directory structure

```text
infrastructure/kubernetes/
├── database/
│   ├── kustomization.yaml
│   ├── commondb-statefulset.yaml
│   ├── commondb-service.yaml
│   └── commondb-headless-service.yaml
│
└── overlays/
    └── local/
        ├── kustomization.yaml
        ├── postgres-resources-patch.yaml
        └── postgres-annotation-patch.yaml
```

The database base contains:

1. PostgreSQL StatefulSet.
2. PostgreSQL ClusterIP Service.
3. PostgreSQL Headless Service.

Completed database migration Jobs are excluded because they are historical resources rather than part of the ongoing database workload definition.

### Base Kustomization

File: `infrastructure/kubernetes/database/kustomization.yaml`

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - commondb-statefulset.yaml
  - commondb-service.yaml
  - commondb-headless-service.yaml
```

The `resources` section identifies the manifests Kustomize must include in the rendered output.

## 4. Environment Overlay

File: `infrastructure/kubernetes/overlays/local/kustomization.yaml`

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization

resources:
  - ../../database

labels:
  - pairs:
      environment: local
      managed-by: kustomize
    includeSelectors: false
    includeTemplates: false

patches:
  - path: postgres-resources-patch.yaml

  - path: postgres-annotation-patch.yaml
    target:
      group: apps
      version: v1
      kind: StatefulSet
      name: commondb
      namespace: devops-platform
```

The overlay references the database base and applies environment-specific transformations and patches.

### Labels

The `labels` transformer adds:

```yaml
environment: local
managed-by: kustomize
```

These labels are added to resource metadata.

The configuration uses:

- `includeSelectors: false`
- `includeTemplates: false`

This prevents the transformation from modifying workload selectors or Pod-template labels.

This is important because selector changes can violate immutable-field constraints, while Pod-template changes can trigger workload rollouts.

## 5. Strategic Merge Patch

Strategic Merge Patch allows us to modify selected fields in an existing Kubernetes resource without duplicating its complete manifest.

File: `postgres-resources-patch.yaml`

```yaml
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: commondb
  namespace: devops-platform
spec:
  template:
    spec:
      containers:
        - name: postgres
          resources:
            requests:
              cpu: 200m
              memory: 256Mi
            limits:
              cpu: 750m
              memory: 768Mi
```

### Purpose

The base defines the original resource values:

| Resource | Base |
|---|---:|
| CPU request | 100m |
| Memory request | 128Mi |
| CPU limit | 500m |
| Memory limit | 512Mi |

The local overlay overrides them:

| Resource | Local overlay |
|---|---:|
| CPU request | 200m |
| Memory request | 256Mi |
| CPU limit | 750m |
| Memory limit | 768Mi |

Kustomize merges the patch with the base and generates the final manifest.

The original base manifest remains unchanged.

### Important consideration

The patch modifies the StatefulSet Pod template.

Any change to the Pod template causes the StatefulSet controller to initiate a rollout.

During our practical implementation, PostgreSQL's Pod was replaced successfully, while its existing PVC and PV were retained.

## 6. JSON 6902 Patch

JSON 6902 patches provide precise control over resource fields using explicit operations and JSON Pointer paths.

File: `postgres-annotation-patch.yaml`

```yaml
- op: add
  path: /metadata/annotations
  value:
    maintenance-window: local-lab
```

The patch adds the following annotation to the PostgreSQL StatefulSet:

```yaml
metadata:
  annotations:
    maintenance-window: local-lab
```

The patch targets the StatefulSet through the `target` selector in the overlay Kustomization.

### JSON 6902 Operations

| Operation | Purpose |
|---|---|
| `add` | Adds an object property or array element |
| `remove` | Removes an existing property or array element |
| `replace` | Replaces an existing value |
| `move` | Moves a value from one path to another |
| `copy` | Copies a value to another path |
| `test` | Verifies that a value matches the expected value |

### JSON Pointer

JSON Pointer identifies the exact field to modify.

Example:

```text
/spec/template/spec/containers/0/resources/limits/cpu
```

This identifies the CPU limit of the first container.

Array indexes are zero-based.

Special characters must be escaped:

- `~` becomes `~0`
- `/` becomes `~1`

### Strategic Merge vs JSON 6902

| Strategic Merge Patch | JSON 6902 Patch |
|---|---|
| Uses Kubernetes-style YAML structure | Uses explicit operations |
| Merges resource fields | Targets exact paths |
| Convenient for nested configuration changes | Useful for precise field operations |
| Uses resource structure and merge behavior | Uses JSON Pointer paths |

Use Strategic Merge Patch for straightforward Kubernetes configuration changes. Use JSON 6902 when precise field-level operations or explicit preconditions are required.

## 7. Rendering and Validation

Kustomize supports rendering and validating configurations before applying them.

### Render manifests

```bash
kubectl kustomize infrastructure/kubernetes/database
```

Renders the database base.

```bash
kubectl kustomize infrastructure/kubernetes/overlays/local
```

Renders the complete local configuration.

### Save rendered output

```bash
kubectl kustomize infrastructure/kubernetes/overlays/local \
  > /tmp/database-rendered.yaml
```

The generated YAML can be inspected before deployment.

### Client-side and server-side validation

```bash
kubectl apply --dry-run=client \
  -k infrastructure/kubernetes/overlays/local
```

```bash
kubectl apply --dry-run=server \
  -k infrastructure/kubernetes/overlays/local
```

Server-side dry-run sends the proposed resources to the API Server for validation without persisting them.

### Review differences

```bash
kubectl diff -k infrastructure/kubernetes/overlays/local
```

This compares the rendered desired configuration against live cluster resources.

Review the output before applying changes.

Note: `kubectl diff` normally returns exit code `1` when differences are detected. This is not necessarily an error.

## 8. Applying Kustomize Configuration

Apply the local overlay:

```bash
kubectl apply -k infrastructure/kubernetes/overlays/local
```

Verify resources:

```bash
kubectl get statefulset,service,pvc -n devops-platform
```

Verify Pods:

```bash
kubectl get pods -n devops-platform
```

Inspect StatefulSet labels:

```bash
kubectl get statefulset commondb \
  -n devops-platform --show-labels
```

Inspect annotations:

```bash
kubectl get statefulset commondb \
  -n devops-platform -o jsonpath='{.metadata.annotations}'
```

Inspect container resource settings:

```bash
kubectl get statefulset commondb \
  -n devops-platform \
  -o jsonpath='{.spec.template.spec.containers[?(@.name=="postgres")].resources}'
```

## 9. StatefulSet Rollout and Persistent Storage

During the practical implementation, the PostgreSQL resource requests and limits were changed through the local overlay.

The patch modified the Pod template, triggering a StatefulSet rollout.

The new PostgreSQL Pod was created successfully.

### Verification results

- StatefulSet remained 1/1 Ready.
- PostgreSQL Pod was replaced successfully.
- New Pod received a different IP address.
- Existing PVC remained Bound.
- Existing PV identity remained unchanged.
- Database data remained accessible.
- Product Service readiness passed.
- Order Service readiness passed.

This demonstrated that changing a StatefulSet Pod template can replace the Pod without deleting its persistent storage.

### Important storage considerations

- StatefulSet PVCs provide persistent storage across Pod replacement.
- Deleting a PVC can result in loss of the underlying volume depending on its reclaim policy and storage provider.
- Persistent storage does not replace database backups.
- Single-replica PostgreSQL still experiences downtime during certain replacement and maintenance operations.
- A PVC's requested capacity is not necessarily a hard storage quota in every local storage implementation.

## 10. Helm vs Kustomize in This Project

The project intentionally uses both Helm and Kustomize.

| Area | Tool | Reason |
|---|---|---|
| Product Service | Helm | Versioned application releases and configurable charts |
| Order Service | Helm | Versioned releases and application configuration |
| PostgreSQL StatefulSet | Kustomize | Existing Kubernetes manifests with environment-specific customization |
| PostgreSQL Services | Kustomize | Simple reusable resource definitions and overlays |

Tool selection is based on lifecycle and configuration requirements, not simply whether a resource is an application or database.

Helm could also manage PostgreSQL, and Kustomize could manage application workloads. Both are valid approaches.

### Ownership rule

Each Kubernetes resource should have one authoritative declarative owner.

In this project:

- Helm owns Product Service and Order Service resources.
- Kustomize owns PostgreSQL StatefulSet and Services.
- Kubernetes Secrets are managed separately.

Avoid managing the same resource through both Helm and Kustomize, as this can create conflicting desired configurations.

## 11. Production Considerations and Limitations

1. **Configuration management:** Keep common configurations in the base and environment-specific changes in overlays.

2. **Immutable selectors:** Avoid modifying Deployment and StatefulSet selectors after resource creation.

3. **Pod-template changes:** Understand that changing Pod-template labels, annotations, images, or resources can trigger rollouts.

4. **Secrets:** Do not store plaintext credentials in Kustomize manifests or generated files committed to Git. Use an appropriate external secrets-management solution.

5. **Validation:** Render, validate and review changes before applying them.

6. **Storage:** Be particularly careful when changing StatefulSet volume claim templates or deleting PVCs.

7. **GitOps:** Kustomize can be used with Argo CD and Flux to render and continuously reconcile declarative Kubernetes configuration.

8. **Rollback:** Kustomize does not provide Helm-style release history or built-in rollback. Use Git history to restore earlier configurations and review the resulting changes before applying them.

9. **Pruning:** Resource deletion and pruning should be deliberate. Understand which resources are owned by an overlay before removing them.

10. **Environment separation:** Use appropriate overlays and environment-specific security, resource and storage configurations rather than copying complete manifests.

## 12. Key Learnings

Through this implementation, we covered:

- Kustomize architecture and resource composition.
- Base and overlay configuration.
- Resource labels and transformations.
- Strategic Merge Patches.
- JSON 6902 patches and operations.
- Rendering and manifest inspection.
- Client-side and server-side dry-run.
- Difference inspection using `kubectl diff`.
- Applying environment-specific configurations.
- StatefulSet rollout behavior.
- Persistent storage verification after Pod replacement.
- Helm and Kustomize coexistence and resource ownership.

**Milestone outcome:** PostgreSQL StatefulSet and Services are now managed through a Kustomize base and local overlay. Application resources continue to be managed through Helm.
