# Q2 (a) – Automated CI/CD Pipeline

The pipeline for this question lives in other folders, because GitHub Actions only runs workflow files from `.github/workflows/` and the pipeline builds the Cats vs Dogs app from Q1.

| What | Where |
|---|---|
| Pipeline definition (GitHub Actions YAML) | [`.github/workflows/cicd.yml`](../.github/workflows/cicd.yml) |
| Application built, tested and deployed by the pipeline | [`Q1/app/`](../Q1/app/) |
| Kubernetes Deployment it updates | [`Q1/k8s/deployment-with-config.yaml`](../Q1/k8s/deployment-with-config.yaml) (namespace `catsdogs`) |
| Submission: write-up, screenshots and PDF report | [`Submission/Q2a/`](../Submission/Q2a/) |
| Pipeline runs | https://github.com/EvanJohnMathew/DevOps_ETE/actions/workflows/cicd.yml |
| Docker Hub image and version tags | https://hub.docker.com/r/evanjohnmathew/cats-dogs/tags |

## Pipeline stages

1. **Build** (GitHub-hosted): `npm install`, build the Docker image tagged `v<run number>-<short commit SHA>`.
2. **Test** (GitHub-hosted): `npm test`, then run the built container and check `/health`.
3. **Publish** (GitHub-hosted): push the version tag and `latest` to Docker Hub, using the `DOCKERHUB_TOKEN` repository secret.
4. **Deploy** (self-hosted runner on the Kubernetes host): `kubectl set image`, wait for the rolling update, and verify that `/health` reports the new version.

The pipeline runs automatically on every push to `main` that changes `Q1/app/**` or the workflow file, and can also be started manually.
