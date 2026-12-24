
# Container Image Vulnerability Scanning

## 1. Objective

Integrate container image vulnerability scanning into the DevSecOps workflow to identify known security vulnerabilities in:

- Operating system packages.
- Application dependencies.
- Container images.

The objective is to identify vulnerable components, assess findings, remediate where practical, and eventually enforce security policies through CI/CD pipelines.

## 2. Scanning Tool

**Tool:** Trivy  
**Version:** 0.77.0  
**Installation:** Installed locally in WSL Ubuntu using the official Aqua Security repository.

Trivy scans container images and identifies known vulnerabilities by comparing detected package versions against its vulnerability database.

### Images scanned

| Service | Image |
|---|---|
| Product Service | `product-service:v6` |
| Order Service | `order-service:v4` |

### Initial scan commands

```bash
trivy image product-service:v6
trivy image order-service:v4
```

To display only HIGH and CRITICAL vulnerabilities:

```bash
trivy image --scanners vuln --severity HIGH,CRITICAL product-service:v6
```

## 3. Baseline Scan Results

Both application images initially reported identical vulnerability counts.

### Operating system packages

Base operating system: Debian 13 (Trixie)

| Severity | Findings |
|---|---:|
| CRITICAL | 0 |
| HIGH | 53 |
| MEDIUM | 74 |
| LOW | 68 |
| UNKNOWN | 19 |
| **Total** | **214** |

### Python dependencies

| Severity | Findings |
|---|---:|
| CRITICAL | 0 |
| HIGH | 0 |
| MEDIUM | 5 |
| LOW | 1 |
| UNKNOWN | 0 |
| **Total** | **6** |

The initial Python findings were associated with the installed pip package.

**Observation:** The majority of the initial findings originated from operating system packages rather than application dependencies.

## 4. Remediation Activities

### 4.1 Python package updates

The initial scan identified vulnerabilities associated with pip 25.0.1.

The Dockerfiles were updated to install an upgraded pip version and application dependencies.

The setuptools package was also upgraded.

Example Dockerfile commands:

```dockerfile
RUN python -m pip install --no-cache-dir --upgrade pip setuptools && \
    python -m pip install --no-cache-dir -r requirements.txt
```

The active setuptools installation was verified inside both images:

```bash
docker run --rm --entrypoint python product-service:v6 -c \
"import setuptools; print(setuptools.__version__, setuptools.__file__)"

docker run --rm --entrypoint python order-service:v4 -c \
"import setuptools; print(setuptools.__version__, setuptools.__file__)"
```

Both images reported setuptools version `84.2.1`.

After remediation, the original pip vulnerability findings were no longer reported. However, Trivy continued reporting setuptools vulnerabilities against version 70.3.0 through its SBOM inventory, despite the active installation and package metadata showing version 84.2.1. This remains an unresolved detection discrepancy.

### 4.2 Base image evaluation

Both application images use:

```dockerfile
FROM python:3.12-slim
```

The image was inspected to identify its operating system and package versions.

Findings:

- The base image uses Debian 13 (Trixie).
- The application Dockerfiles do not install additional Debian packages.
- Comparing the installed Debian package inventories of the base and Product Service images showed no differences.
- Refreshing the configured APT package indexes did not report available package upgrades at the time of testing.

An alternative based on Debian Bookworm was also evaluated.

| Base image | HIGH | CRITICAL |
|---|---:|---:|
| Python 3.12 slim (Trixie) | 53 | 0 |
| Python 3.12 slim (Bookworm) | 87 | 2 |

**Decision:** Retain Debian Trixie for now. Switching to an older Debian release did not improve the scan results.

## 5. Scanner Inventory Discrepancy

After upgrading setuptools to `84.2.1`, Trivy continued reporting vulnerabilities associated with setuptools `70.3.0`.

The JSON report showed two separate setuptools entries:

- Version `84.2.1`, detected from Python package metadata.
- Version `70.3.0`, detected through SBOM inventory.

The active Python installation and package metadata both confirmed version `84.2.1`.

The discrepancy has not been conclusively explained.

**Current assessment:** Record this as an unresolved scanner inventory discrepancy. Do not automatically classify it as a false positive or suppress the finding without further validation.

## 6. Important Security Observations

1. A successful container image build does not mean the image is vulnerability-free.
2. Slim images reduce image size but do not guarantee fewer vulnerabilities.
3. Container hardening and vulnerability remediation address different security concerns.
4. A detected CVE does not automatically mean the application is exploitable; package detection alone does not establish runtime reachability.
5. An unavailable fixed version requires an explicit risk assessment rather than an arbitrary package downgrade.
6. Vulnerability databases and package advisories change over time, so scan results must be associated with the scan date and database state.

## 7. Current Status and Limitations

- Trivy has been installed and used to scan both application images.
- Baseline operating system and Python dependency findings have been recorded.
- pip and setuptools upgrades have been applied.
- Debian Bookworm was evaluated and rejected as an alternative base image.
- The setuptools SBOM inventory discrepancy remains unresolved.
- Several Debian operating system vulnerabilities remain.
- No automated CI/CD vulnerability gate has been implemented yet.

## 8. Planned CI/CD Integration

The next step is to integrate image scanning into the CI/CD pipeline.

Initial policy proposal:

| Severity | Initial pipeline policy |
|---|---|
| CRITICAL | Fail the pipeline |
| HIGH | Review and remediate, or document an approved exception |
| MEDIUM | Track and prioritize |
| LOW / UNKNOWN | Track and review according to risk |

The policy will be refined as the pipeline is implemented.

The scan should run after image build and before image publication or deployment.

## 9. Future Improvements

- Generate and retain Software Bills of Materials (SBOMs).
- Compare findings using an independent scanner such as Grype.
- Introduce vulnerability exception management with documented justification and review dates.
- Integrate secret scanning using Gitleaks.
- Evaluate image signing and verification using Cosign.
- Automate image scanning and security gates in CI/CD.
