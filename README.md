# DevOps Task

A small FastAPI service, containerized, checked in CI and deployed to AWS with Terraform. This is a **partial submission**: I could not complete every requirement. The AWS resources were destroyed after testing.

## Status

| Area | Status |
|---|---|
| App, unit tests, Dockerfile, Docker Compose | Done |
| Pull request checks (ruff, pytest with coverage, hadolint, shellcheck step, Trivy) | Done |
| Terraform (EC2, ECR, security group, IAM, CloudWatch, S3 state) | Done on staging |
| Build and deploy pipeline on push to main | Not done |
| Kubernetes | Not done |
| Observability stack | Not done |
| `system_health.sh` | Not done |

## Architecture (what exists)

```mermaid
flowchart LR
  A[Pull request] --> B[Lint, test, scan]
  C[Manual docker build and push] --> D[ECR]
  D --> E[EC2 container]
  E --> F[CloudWatch Logs]
```

## Run locally

Needs Docker, and Python 3.13 or newer for tests.

```bash
docker compose up -d --build
curl http://localhost:8080/health
docker compose down
```

## Tests

```bash
pip install -r requirements-dev.txt
ruff check .
pytest --cov=app --cov-report=term-missing
```

Image size: 114MB on disk, 26.7MB compressed.

## Terraform

Needs Terraform 1.10+, AWS credentials and an existing versioned S3 bucket for state.

```bash
cd terraform
terraform init -backend-config="bucket=<bucket>" -backend-config="key=staging/terraform.tfstate"
terraform apply -target=aws_ecr_repository.app -var-file=staging.tfvars
# build the image and push it to the ECR repository with tag 0.1.0
terraform apply -var-file=staging.tfvars
terraform destroy -var-file=staging.tfvars
```

For production, use `production.tfvars` and a separate state key (`terraform init -reconfigure`).

Evidence of the pull request checks, plan, apply, running app and logs is in `docs/evidence/`.

## Design decisions

- **Alpine over distroless:** small, and still has a shell for debugging.
- **EC2 over ECS or EKS:** simplest target for one small service.
- **No SSH:** only port 80 is open; the instance role allows access through SSM.
- **Immutable ECR tags:** a tag cannot silently change.

## Deployment and rollback

Deployment was manual: I built and pushed the image, and Terraform created the server. The server bootstrap script installs `/usr/local/bin/deploy.sh <tag>`, which pulls the image, checks `/health` and restores the previous image on failure. The rollback path has **not been tested**, and no pipeline calls the script.

## Security

- The container runs as a non-root user.
- The EC2 instance uses an IAM role, with no static keys on the server. It has a narrow ECR and logs policy plus the AWS managed SSM policy.
- Pull requests fail on CRITICAL vulnerabilities found by Trivy.
- Traffic is plain HTTP.
- Terraform was applied from a temporary administrator IAM user.

## Rough monthly cost

One t3.micro in ap-southeast-1 with a public IPv4 address, disk, ECR and logs: about USD 14-18 before tax.

## With more time

Finish the deploy pipeline with GitHub OIDC, the Kubernetes manifests, the monitoring stack and the health script. Add HTTPS.
