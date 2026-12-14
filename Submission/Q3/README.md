# Q3 – Node.js Application with Git, GitHub Actions, Docker and Docker Compose

**Application:** Task Board, a basic Node.js (Express 5) web app that stores tasks in MongoDB.
**Environment:** Windows 11, Git 2.45, Node.js, Docker 29.6 / Docker Compose v5.3.

## Submission links

| Required item | Link / file |
|---|---|
| GitHub repository link | https://github.com/EvanJohnMathew/DevOps_ETE (project in the [`Q3/`](https://github.com/EvanJohnMathew/DevOps_ETE/tree/main/Q3) folder) |
| Pull Request | https://github.com/EvanJohnMathew/DevOps_ETE/pull/1 |
| Screenshot of successful GitHub Actions workflow | [05_github_actions_runs.png](screenshots/05_github_actions_runs.png), [06_github_actions_run_detail.png](screenshots/06_github_actions_run_detail.png) |
| Docker Hub image link | https://hub.docker.com/r/evanjohnmathew/task-board (tags `1.0.0`, `latest`) |
| Screenshot of running containers using Docker Compose | [10_compose_up.png](screenshots/10_compose_up.png), [13_browser_app_running.png](screenshots/13_browser_app_running.png) |

Project files: [project/](project/), with `app.js`, `server.js`, `test.js`, `package.json`, `Dockerfile`, `docker-compose.yml` and the workflow `q3-ci.yml`.

---

## The application

| Route | Purpose |
|---|---|
| `GET /` | Lists all tasks from MongoDB, with a form to add one |
| `POST /tasks` | Adds a task (title is validated: required, max 200 characters) |
| `POST /tasks/:id/delete` | Deletes a task (added via the feature branch and PR) |
| `GET /health` | Returns JSON health, including whether the MongoDB connection is up |

- `npm run build`: syntax-checks and loads the application modules. This is the "does it build" check.
- `npm test`: starts the server and tests `/health`, the home page and input validation, without needing a database.

## Task 1 – Configure Git locally and connect to GitHub (2 marks)

```powershell
git config --global user.name  "EvanJohnMathew"
git config --global user.email "evanjmathew04@gmail.com"
git remote -v          # origin -> https://github.com/EvanJohnMathew/DevOps_ETE.git
git add Q3 .github/workflows/q3-ci.yml
git commit -m "Add Q3 Task Board: Node.js + MongoDB app, Dockerfile, Docker Compose and CI workflow"
git push origin main
```

![Git configure and connect](screenshots/01_git_configure_connect.png)

## Task 2 – Feature branch, code change and Pull Request merge (2 marks)

1. Created the branch **`feature/delete-task`**.
2. **Code change:** added a Delete button for each task and a new `POST /tasks/:id/delete` route that rejects invalid IDs with HTTP 400, plus a test for it.
3. Committed and pushed the branch.

![Feature branch](screenshots/02_feature_branch_change.png)

4. Opened **Pull Request #1** (`feature/delete-task` → `main`). The CI checks passed on the PR ("2 checks passed").
5. **Merged** the PR on GitHub, then synced local `main`. The graph shows the merge commit `76b80c2`.

![Pull request merged](screenshots/04_pull_request_merged.png)
![Local main after merge](screenshots/03_pr_merged_main.png)

## Tasks 3 and 4 – GitHub Actions workflow on push: install dependencies and check the build (2 + 2 marks)

[`.github/workflows/q3-ci.yml`](project/q3-ci.yml):

```yaml
on:
  push:            # every push, on any branch, that changes Q3/
    paths: ["Q3/**", ".github/workflows/q3-ci.yml"]
  pull_request:
    branches: [main]
defaults:
  run:
    working-directory: Q3
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4      # Node 22 with npm cache
      - run: npm ci                      # install dependencies (exact versions from package-lock.json)
      - run: npm run build               # check the application builds
      - run: npm test                    # run tests
      - run: docker build -t task-board:ci .   # check the Docker image builds
```

**Result:** all 4 runs succeeded. They were triggered by:
- the push to `main`;
- the push to `feature/delete-task`;
- the pull request;
- the merge into `main`.

![Workflow runs](screenshots/05_github_actions_runs.png)
![Workflow run detail](screenshots/06_github_actions_run_detail.png)

## Task 5 – Dockerfile (3 marks)

```dockerfile
FROM node:22-alpine                 # small official base image
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --omit=dev               # production dependencies only, cached layer
COPY app.js server.js ./
ENV PORT=3000 NODE_ENV=production
EXPOSE 3000
USER node                           # don't run as root
HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD wget -qO- http://localhost:3000/health || exit 1
CMD ["node", "server.js"]
```

**Design choices:**
- Dependencies are copied before the source, so the Docker build cache is reused when only the code changes.
- `.dockerignore` keeps `node_modules`, `.git` and the tests out of the image.
- The container runs as a non-root user, and the built-in `HEALTHCHECK` lets Docker and Compose know when the app is ready.
- The server handles `SIGTERM`, so `docker stop` is quick and clean.

## Task 6 – Build, tag and push to Docker Hub (2 marks)

```powershell
docker build -t evanjohnmathew/task-board:1.0.0 Q3
docker tag evanjohnmathew/task-board:1.0.0 evanjohnmathew/task-board:latest
docker push evanjohnmathew/task-board:1.0.0
docker push evanjohnmathew/task-board:latest
```

![Build, tag, push](screenshots/07_docker_build_tag_push.png)
![Docker Hub](screenshots/08_docker_hub_page.png)

**Image link:** https://hub.docker.com/r/evanjohnmathew/task-board

## Task 7 – docker-compose.yml: Node.js app and MongoDB (3 marks)

![Compose file](screenshots/09_compose_file.png)

| Service | Image | Notes |
|---|---|---|
| `app` | `evanjohnmathew/task-board:1.0.0` | Port 3000 published. Connects using `MONGO_URL=mongodb://mongo:27017/taskboard`. Starts only once MongoDB is **healthy** (`depends_on: condition: service_healthy`) |
| `mongo` | `mongo:7` | Healthcheck via `mongosh ping`. Data stored on the named volume. **No host port published** |

Both services use `restart: unless-stopped`.

## Task 8 – Networking and persistent storage (2 marks)

**Networking:**
- A custom bridge network, **`taskboard-net`** (subnet `172.20.0.0/16`), connects both containers.
- The app reaches the database by its **service name** `mongo`, which Docker's built-in DNS resolves to `172.20.0.2`.
- MongoDB has **no host port binding**, so it's reachable only by containers on `taskboard-net`, not from the host or the network. That is good security practice.

![Networking](screenshots/11_compose_networking.png)

**Persistent storage:** the named volume **`mongo-data`** is mounted at `/data/db`. To test it:
1. Added 3 tasks.
2. Ran `docker compose down`, which **removed both containers and the network**.
3. Confirmed the volume `q3_mongo-data` still existed.
4. Ran `docker compose up -d` again.

All 3 tasks were still there.

![Persistence test](screenshots/14_persistence_test.png)
![App after recreating containers](screenshots/15_browser_after_recreate.png)

## Task 9 – Start the containers and verify (2 marks)

```powershell
docker compose up -d --wait
docker compose ps
```

**Result:**
- Both containers show **`Up (healthy)`**.
- `/health` reports `"database":"connected"`.
- Tasks added over HTTP are stored in MongoDB (confirmed with `mongosh`) and show up in the browser at http://localhost:3000.

![Compose up](screenshots/10_compose_up.png)
![App verification](screenshots/12_app_verify.png)
![App running in browser](screenshots/13_browser_app_running.png)

## Conclusion

The Task Board app was managed end to end:
- **Git** for version control, with a feature-branch and pull-request workflow.
- **GitHub Actions** automatically installs, builds, tests and checks the Docker build on every push and PR.
- **Docker** packages the app as a small, secure image, published to **Docker Hub** with version tags.
- **Docker Compose** runs the app with MongoDB on an isolated network, with persistent storage that survives the containers being recreated.
