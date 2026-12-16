---
trigger: glob
globs: "*.tf, infra/**, Dockerfile, .github/workflows/*.yml, .github/workflows/*.yaml"
description: "Infrastructure rules for Terraform, Dockerfile and GitHub Actions: no applies without approval, least privilege, free-tier cost guardrails, public repository hygiene."
---

# Infrastructure rules (§11)

- Write and edit infrastructure code, but never run `terraform apply`, `gcloud` mutating commands, or deploy steps yourself. Show the plan or command and wait for explicit approval.
- Every change here needs human review before merge, especially IAM.
- Least privilege: a dedicated service account per workload (API, worker, migration job) with only the roles it needs.
- No service account keys. GitHub Actions authenticates through Workload Identity Federation, restricted to this repository and the main branch because the repository is public.
- Cost guardrails: Cloud Run min instances 0 and a max-instances cap; a Cloud Billing budget with alerts (alerts do not stop spend); prefer Always Free eligible resources; clean up unused Artifact Registry images.
- Regions: Cloud Run in `europe-west2` and Neon in `aws-eu-west-2` (both London). The photo and tiles buckets live in `us-central1` for the Cloud Storage Always Free allowance.
- Photo bucket is private and accessed through signed URLs. The tiles bucket is public read-only with CORS and range requests enabled.
- Secrets live in Secret Manager and are injected into Cloud Run at deploy time. Never put values in Terraform state, workflow files or the image.
- Deployments: build and tag the image, push to Artifact Registry, run migrations as a Cloud Run job, deploy a new revision with no traffic, smoke test it, then shift traffic. Roll back by routing traffic to the previous revision.
- The database is Neon, created outside Terraform unless a maintained provider is adopted. Record that decision in an ADR.
- Pin versions of actions, base images and providers. Do not add third-party actions without stating why.
