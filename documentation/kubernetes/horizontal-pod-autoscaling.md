# Horizontal Pod Autoscaling (HPA)

## 1. Overview

Horizontal Pod Autoscaling automatically adjusts the number of replicas of a scalable Kubernetes workload based on observed resource utilization or other configured metrics.

In this project, HPA manages the Product Service Deployment using CPU utilization.

HPA changes the Deployment's desired replica count through the Kubernetes scale subresource. The Deployment controller then reconciles the actual Pods.

## 2. Architecture

The scaling flow:

1. Product Service Pods consume CPU.
2. Kubelet exposes resource usage through the metrics pipeline.
3. Metrics Server collects resource metrics from kubelets.
4. Metrics Server exposes metrics through the Kubernetes Metrics API.
5. HPA controller reads the metrics and calculates the desired replica count.
6. HPA updates the target Deployment's scale subresource.
7. Deployment controller creates or removes Pods to match the desired count.

Metrics Server provides current resource metrics, not historical monitoring data.

Prometheus will be introduced later for monitoring, historical metrics and alerting.

## 3. Metrics Server

Metrics Server was installed in the Kind cluster.

Verified APIService:

`v1beta1.metrics.k8s.io`

The APIService reported `AVAILABLE=True`.

Commands used:

```bash
kubectl top nodes
kubectl top pods -n devops-platform
kubectl get apiservice v1beta1.metrics.k8s.io

