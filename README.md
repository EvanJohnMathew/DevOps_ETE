# DevOps End Trimester Examination – MCA523-5

The Cats vs Dogs web application deployed on Kubernetes, with a CI/CD pipeline and monitoring.

| Path | Contents |
|---|---|
| `Q1/app/` | Cats vs Dogs Node.js application (Dockerfile, tests) |
| `Q1/k8s/` | Kubernetes manifests: Deployment, Service, Job, CronJob, ConfigMap, Secret |
| `Q1/helm/cats-dogs/` | Helm chart |
| `.github/workflows/cicd.yml` | CI/CD pipeline: build → test → push to Docker Hub → deploy to Kubernetes |
| `Submission/` | Submission files for each question, with screenshots and reports |
| `tools/` | Helper scripts used to capture command output and screenshots |

Docker Hub image: https://hub.docker.com/r/evanjohnmathew/cats-dogs
