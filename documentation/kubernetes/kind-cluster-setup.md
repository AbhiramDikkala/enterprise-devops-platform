
# Kind Kubernetes Cluster Setup

## 1. Objective

Set up a local Kubernetes cluster using Kind (Kubernetes IN Docker) to develop and test Kubernetes deployments for the Enterprise DevOps Platform.

Kind runs Kubernetes cluster nodes as Docker containers, allowing us to learn and test Kubernetes without requiring cloud infrastructure.

## 2. Environment

| Component | Version / Configuration |
|---|---|
| Operating System | Ubuntu 24.04.5 LTS (WSL2) |
| Docker Engine | 29.10.2 |
| Kind | v0.30.0 |
| kubectl | v1.38.0 |
| Kubernetes | v1.34.0 |
| Container Runtime | containerd |
| Cluster Name | devops-platform |

## 3. Cluster Architecture

Created a three-node Kubernetes cluster:

| Node | Role |
|---|---|
| devops-platform-control-plane | Control Plane |
| devops-platform-worker | Worker |
| devops-platform-worker2 | Worker |

### Architecture Overview

- **Control Plane:** Manages cluster state and workload scheduling.
- **Worker Nodes:** Run application workloads.
- **API Server:** Exposes the Kubernetes API.
- **etcd:** Stores cluster configuration and state.
- **Scheduler:** Assigns Pods to suitable worker nodes.
- **Controller Manager:** Maintains the desired cluster state.

## 4. Cluster Configuration

Configuration file:

`infrastructure/kubernetes/kind/cluster.yaml`

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: devops-platform

nodes:
  - role: control-plane

  - role: worker

  - role: worker
```

## 5. Cluster Creation

Create the cluster using:

```bash
kind create cluster \
  --config infrastructure/kubernetes/kind/cluster.yaml \
  --name devops-platform
```

## 6. Cluster Verification

Check cluster connectivity:

```bash
kubectl cluster-info --context kind-devops-platform
```

List cluster nodes:

```bash
kubectl get nodes -o wide
```

List Pods across all namespaces:

```bash
kubectl get pods -A
```

## 7. Verification Results

- All three Kubernetes nodes reached `Ready` status.
- Kubernetes control plane started successfully.
- CoreDNS Pods were running.
- kube-proxy Pods were running on all three nodes.
- kindnet networking Pods were running.
- Local-path storage provisioner was running.
- No system Pods reported failures during initial verification.

## 8. Important Kubernetes System Components

| Component | Responsibility |
|---|---|
| kube-apiserver | Kubernetes API entry point |
| etcd | Cluster state storage |
| kube-scheduler | Pod scheduling |
| kube-controller-manager | Cluster reconciliation |
| CoreDNS | Cluster DNS and service discovery |
| kube-proxy | Service networking |
| kindnet | Pod networking |

## 9. Outcome

Successfully created and verified a three-node local Kubernetes cluster using Kind.

The cluster is ready for deploying the Product Service and Order Service.

## 10. Next Steps

- Understand Kubernetes workload resources.
- Deploy Product Service and Order Service.
- Configure Kubernetes Services and application connectivity.
- Introduce ConfigMaps, Secrets and health probes.
- Configure persistent storage and resource management.
