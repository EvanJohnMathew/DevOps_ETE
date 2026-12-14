# DevOps End Trimester Examination – MCA523-5

The Cats vs Dogs web application deployed on Kubernetes, with a CI/CD pipeline and monitoring, and a Node.js + MongoDB Task Board app with Git, GitHub Actions and Docker Compose.

**Complete report (all questions):** [`Submission/DevOps_ETE_Complete_Report.pdf`](Submission/DevOps_ETE_Complete_Report.pdf) · [Word version](Submission/DevOps_ETE_Complete_Report.docx)

| Question | Source | Submission |
|---|---|---|
| 1 (a) Kubernetes Deployment, Service, scaling, rolling update | [`Q1/app/`](Q1/app/), [`Q1/k8s/`](Q1/k8s/) | [`Submission/Q1a/`](Submission/Q1a/) |
| 1 (b) Job, CronJob, ConfigMap, Secret, Helm | [`Q1/k8s/`](Q1/k8s/), [`Q1/helm/cats-dogs/`](Q1/helm/cats-dogs/) | [`Submission/Q1b/`](Submission/Q1b/) |
| 2 (a) CI/CD pipeline with GitHub Actions | [`Q2a/`](Q2a/) → [`.github/workflows/cicd.yml`](.github/workflows/cicd.yml) | [`Submission/Q2a/`](Submission/Q2a/) |
| 2 (b) Prometheus, Alertmanager, Grafana | [`Q2b/`](Q2b/) | [`Submission/Q2b/`](Submission/Q2b/) |
| 3 Git, GitHub Actions, Docker Hub, Docker Compose | [`Q3/`](Q3/), [`.github/workflows/q3-ci.yml`](.github/workflows/q3-ci.yml) | [`Submission/Q3/`](Submission/Q3/) |

`tools/` holds the helper scripts used to capture command output and screenshots and to build the report.

Docker Hub images: https://hub.docker.com/r/evanjohnmathew/cats-dogs and https://hub.docker.com/r/evanjohnmathew/task-board
