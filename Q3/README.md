# Task Board

A basic Node.js (Express) web application that stores tasks in MongoDB. It is built and run with Docker Compose.

## Run

```bash
docker compose up -d
```

Open http://localhost:3000. The health check is at http://localhost:3000/health.

## Develop

```bash
npm ci
npm run build   # syntax/load check
npm test
```

Docker Hub image: https://hub.docker.com/r/evanjohnmathew/task-board
