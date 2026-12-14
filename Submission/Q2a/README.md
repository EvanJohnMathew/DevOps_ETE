# Q2 (a) – Automated CI/CD Pipeline for the Cats vs Dogs Application

**Tool:** GitHub Actions
**Repository:** https://github.com/EvanJohnMathew/DevOps_ETE
**Pipeline runs:** https://github.com/EvanJohnMathew/DevOps_ETE/actions
**Container registry:** Docker Hub, https://hub.docker.com/r/evanjohnmathew/cats-dogs
**Target cluster:** Docker Desktop Kubernetes, Deployment `cats-dogs` in namespace `catsdogs` (from Q1), http://localhost:30080

## Submission checklist

| Required item | File / evidence |
|---|---|
| Jenkinsfile or pipeline YAML | [cicd.yml](cicd.yml) (in the repo at `.github/workflows/cicd.yml`) |
| Pipeline execution screenshot | [03_actions_runs_list.png](screenshots/03_actions_runs_list.png), [04_pipeline_run5_success.png](screenshots/04_pipeline_run5_success.png) |
| Docker image and version tag | `evanjohnmathew/cats-dogs:v5-413f2c9` (and `latest`): [05_docker_hub_image_tags.png](screenshots/05_docker_hub_image_tags.png), [06_docker_hub_tags_page.png](screenshots/06_docker_hub_tags_page.png) |
| Kubernetes deployment update evidence | [07_k8s_deployment_updated.png](screenshots/07_k8s_deployment_updated.png), [08_runner_deploy_log.png](screenshots/08_runner_deploy_log.png) |
| Application accessibility after deployment | [09_app_after_pipeline_deploy.png](screenshots/09_app_after_pipeline_deploy.png) |

---

## Pipeline architecture

```
 git push (main)
      │
      ▼
┌──────────────┐   ┌──────────────┐   ┌────────────────────┐   ┌─────────────────────────┐
│ 1. Build     │──▶│ 2. Test      │──▶│ 3. Publish         │──▶│ 4. Deploy               │
│ npm install  │   │ npm test     │   │ docker login       │   │ kubectl set image       │
│ docker build │   │ run container│   │ docker push :vN-sha│   │ kubectl rollout status  │
│ save artifact│   │ curl /health │   │ docker push :latest│   │ verify /health version  │
└──────────────┘   └──────────────┘   └────────────────────┘   └─────────────────────────┘
  GitHub-hosted       GitHub-hosted        GitHub-hosted            Self-hosted runner
  (ubuntu-latest)     (ubuntu-latest)      (ubuntu-latest)          (DESKTOP-OQI4TH7, Windows)
```

- **Why a self-hosted runner for Deploy:** the Kubernetes cluster runs locally, so GitHub's cloud runners can't reach it. A GitHub Actions runner registered on the cluster host picks up only the deploy job and runs `kubectl` against the `docker-desktop` context.
- **Image versioning:** each run produces a unique, traceable tag, `v<run number>-<short commit SHA>`, for example `v5-413f2c9`. The same value is baked into the image as `APP_VERSION`, so the running app reports exactly which build it is.
- **Secrets:** the Docker Hub access token is stored as the encrypted repository secret `DOCKERHUB_TOKEN`. It never appears in the code or the logs.

## Task 1 – Automatic trigger on push (2 marks)

```yaml
on:
  push:
    branches: [main]
    paths: ["Q1/app/**", ".github/workflows/cicd.yml"]
  workflow_dispatch:
```

Every push to `main` that touches the application or the pipeline starts the workflow without anyone running it. `workflow_dispatch` also allows a manual re-run.

![Pipeline YAML](screenshots/01_pipeline_yaml.png)

**Demonstration:** a developer change (a new footer line on the home page) was committed and pushed. No manual step followed; the push alone triggered the pipeline.

![Developer change pushed](screenshots/02_developer_change_push.png)

## Task 2 – Automated build stage (1 mark)

The **Build application and Docker image** job:
1. checks out the code;
2. sets up Node.js 22 and runs `npm install`;
3. computes the tag `v<run>-<sha>`;
4. runs `docker build --build-arg APP_VERSION=<tag>`;
5. saves the image as a workflow artifact, so the exact same image is tested and published.

## Task 3 – Automated testing stage (2 marks)

The **Test application** job runs two levels of tests, and the pipeline stops here if either fails:
1. **Application tests** (`npm test`, [test.js](../Q1a/app/test.js)): starts the server and checks that `/health` returns `ok`, that voting works (POST `/vote/cats` → 303, and the count increases), and that unknown routes return 404.
2. **Container test:** loads the built image, runs it, and polls `http://localhost:3000/health`. This proves the Docker image itself starts and serves traffic.

## Task 4 – Image publishing stage (2 marks)

The **Push image to Docker Hub** job logs in with `docker/login-action` and the `DOCKERHUB_TOKEN` secret. It then pushes two tags:
- `evanjohnmathew/cats-dogs:v5-413f2c9`: an immutable version tag, used for deployment and rollback;
- `evanjohnmathew/cats-dogs:latest`: points to the newest build.

![Docker Hub tags (API)](screenshots/05_docker_hub_image_tags.png)
![Docker Hub tags page](screenshots/06_docker_hub_tags_page.png)

Every pipeline run has a tag (`v1-620d836` … `v5-413f2c9`), which gives a full release history in the registry.

## Task 5 – Automated deployment stage (2 marks)

The **Deploy to Kubernetes** job runs on the self-hosted runner and:
1. `kubectl set image deployment/cats-dogs cats-dogs=evanjohnmathew/cats-dogs:<tag>`: starts a rolling update. Zero downtime comes from `maxUnavailable: 0`, configured in Q1a.
2. Records `kubernetes.io/change-cause`, so `kubectl rollout history` shows which pipeline run deployed each revision.
3. `kubectl rollout status --timeout=180s`: fails the pipeline if the new pods don't become ready.
4. **Verifies** the deployment by calling `/health` until it reports the new version, and fails the job if it never does.

![Runner deploy log](screenshots/08_runner_deploy_log.png)

## Task 6 – Successful execution and verification (1 mark)

**Run #5 succeeded in 1 m 46 s**, with all four stages green: Build 18 s → Test 22 s → Push 13 s → Deploy 42 s.

![All runs](screenshots/03_actions_runs_list.png)
![Run 5 success](screenshots/04_pipeline_run5_success.png)

The Kubernetes Deployment now runs the pipeline-built image. Rollout history revisions 4–7 were each created by a pipeline run, and all 4 pods serve `v5-413f2c9`:

![Kubernetes updated](screenshots/07_k8s_deployment_updated.png)

The application is reachable after deployment. It shows **Version v5-413f2c9** and the new footer added by the developer change:

![App after deploy](screenshots/09_app_after_pipeline_deploy.png)

## Problems found by the pipeline and how they were fixed

The run history shows two failed runs. Both were genuine issues that the pipeline caught and that were fixed in follow-up commits:

| Run | Failure | Root cause | Fix |
|---|---|---|---|
| #1 | Deploy failed in 0.3 s | The runner executes each step as a `.ps1` file, and the Windows default execution policy blocks scripts | The deploy job's shell runs with `-ExecutionPolicy Bypass` for that process only, so the machine policy is unchanged (commit `ff2f583`) |
| #4 | The Verify step saw the old version | The Node.js app ignored `SIGTERM`, so old pods stayed `Terminating` for the 30 s grace period and still answered requests | The app now shuts down gracefully on `SIGTERM` (pods stop in under 1 s), and Verify retries for up to 30 s (commit `413f2c9`) |

The second fix also improves the zero-downtime rolling updates from Q1a. Old pods now drain and exit promptly, where before they lingered.

## Conclusion

Manual deployment is gone: a `git push` now builds, tests, publishes a versioned image and rolls it out to Kubernetes, with automatic verification. Failed tests or an unhealthy rollout stop the pipeline before users are affected.
