# Kubernetes Ingress and TLS

## 1. Objective

Expose multiple internal microservices through one common HTTP/HTTPS entry point using an Ingress Controller.

## 2. Architecture

- Ingress Controller: F5 NGINX Ingress Controller v5.8.2
- Helm chart: nginx-ingress 2.9.2
- IngressClass: nginx
- Namespace: nginx-ingress
- Application namespace: devops-platform
- Entry point: NodePort 30080 (HTTP), 30443 (HTTPS)
- Hostname: shop.local

## 3. Traffic Routing

| Host | Path | Backend Service | Port |
|---|---|---|---|
| shop.local | /api/v1/products | product-service | 8000 |
| shop.local | /api/v1/orders | order-service | 8001 |

Both application Services remain ClusterIP services.

## 4. Request Flow

Client -> Kind NodePort -> NGINX Ingress Controller
-> Ingress rule matching -> Kubernetes Service
-> Application Pod

The Ingress Controller watches Kubernetes resources and configures NGINX to route traffic to the appropriate backends.

## 5. Hostname Resolution

Added the following entry to the WSL /etc/hosts file:

172.19.0.2 shop.local

This is local lab configuration. Production deployments use DNS pointing to the external load balancer or ingress entry point.

## 6. TLS Configuration

Generated a self-signed certificate for shop.local with:

- RSA 2048-bit key
- 365-day validity
- Subject Alternative Name: DNS:shop.local

Created Kubernetes TLS Secret:

- Name: shop-local-tls
- Namespace: devops-platform
- Type: kubernetes.io/tls

Configured the Ingress TLS section to reference this Secret.

TLS terminates at the NGINX Ingress Controller. Traffic from NGINX to the application Services is HTTP in this lab.

## 7. Validation

HTTP:
- Product endpoint returned HTTP 200.
- Order endpoint returned HTTP 200.

HTTPS:
- Both endpoints returned HTTP 200 using curl -k.
- Default curl verification failed with error 60 because the self-signed certificate was not trusted.
- Supplying the certificate using --cacert allowed successful hostname and certificate verification.

Example:

curl --cacert ~/k8s-ingress-tls/shop.local.crt \
  https://shop.local:30443/api/v1/products

## 8. Important Concepts

- Ingress is a Kubernetes API resource; the Ingress Controller implements its routing behavior.
- Ingress does not eliminate the need for an external entry point.
- Multiple services can share one hostname and external entry point through host/path routing.
- TLS termination decrypts client traffic at the Ingress Controller.
- Certificate encryption and certificate trust are separate concerns.
- A self-signed certificate is suitable for a lab, not a typical public production deployment.

## 9. Production Considerations

- Use certificates issued by a trusted CA.
- Automate certificate renewal.
- Use an appropriate external LoadBalancer or gateway.
- Restrict and monitor access to TLS private keys.
- Consider TLS between the Ingress Controller and backend services where required.
- Evaluate Kubernetes Gateway API for new traffic-management implementations.
