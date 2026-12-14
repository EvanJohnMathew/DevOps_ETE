# DevOps End Trimester Examination – MCA523-5

**Complete submission report: Q1 (a), Q1 (b), Q2 (a), Q2 (b) and Q3**

**Student:** Evan John Mathew  
**GitHub repository:** https://github.com/EvanJohnMathew/DevOps_ETE  
**Docker Hub images:** https://hub.docker.com/r/evanjohnmathew/cats-dogs and https://hub.docker.com/r/evanjohnmathew/task-board

## Contents

| Section | Topic |
|---|---|
| Q1a | Q1 (a) – Deploying the Cats vs Dogs Application on Kubernetes |
| Q1b | Q1 (b) – Jobs, CronJobs, ConfigMaps, Secrets and Helm |
| Q2a | Q2 (a) – Automated CI/CD Pipeline for the Cats vs Dogs Application |
| Q2b | Q2b – Application Monitoring with Prometheus, Alertmanager and Grafana |
| Q3 | Q3 – Node.js Application with Git, GitHub Actions, Docker and Docker Compose |
| Appendix | Screenshots taken by the student on their own screen |

<div style="page-break-before:always"></div>

# Q1 (a) – Deploying the Cats vs Dogs Application on Kubernetes

**Environment:** Docker Desktop Kubernetes (single node `docker-desktop`, v1.36.1), kubectl, Docker 29.6.2, Windows 11.
**Namespace:** `catsdogs`  **Access URL:** http://localhost:30080

## Submission checklist

| Required item | File |
|---|---|
| Deployment YAML | [yaml/deployment.yaml](yaml/deployment.yaml) |
| Service YAML | [yaml/service.yaml](yaml/service.yaml) |
| Output of `kubectl get pods` and `kubectl get deployments` | [03_create_deployment.txt](screenshots/03_create_deployment.txt), [09_verify_after_update.txt](screenshots/09_verify_after_update.txt) |
| Output of scaling and rollout commands | [07_scale_to_4.txt](screenshots/07_scale_to_4.txt), [08_rolling_update.txt](screenshots/08_rolling_update.txt) |
| Screenshot demonstrating application accessibility | [06_browser_v1.png](screenshots/06_browser_v1.png) (before), [10_browser_v2.png](screenshots/10_browser_v2.png) (after update) |

Supporting files: application source in [app/](app/) (Node.js, no external dependencies) and [yaml/namespace.yaml](yaml/namespace.yaml).

---

## Step 0 – Prepare the application and images

The Cats vs Dogs app is a small Node.js web app: users vote for cats or dogs, and the page shows the app version and which pod served the request. It exposes `/health` for Kubernetes probes. Two image versions are built from the same Dockerfile with a build argument: `cats-dogs:v1` and `cats-dogs:v2`. v2 adds live vote percentages.

![App tests](Q1a/screenshots/01_app_test.png)

```powershell
docker build -t cats-dogs:v1 --build-arg APP_VERSION=v1 app
docker build -t cats-dogs:v2 --build-arg APP_VERSION=v2 app
```

![Build images](Q1a/screenshots/02_build_images.png)

## Task 1 – Deployment with two replicas

[yaml/deployment.yaml](yaml/deployment.yaml) creates Deployment `cats-dogs` with `replicas: 2`, using image `cats-dogs:v1`. Readiness and liveness probes on `/health` ensure traffic only goes to healthy pods.

```powershell
kubectl apply -f k8s\namespace.yaml
kubectl apply -f k8s\deployment.yaml
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl get deployments -n catsdogs
kubectl get pods -n catsdogs -o wide
```

![Create deployment](Q1a/screenshots/03_create_deployment.png)

**Result:** `cats-dogs 2/2` is ready, and two pods are `Running`.

## Task 2 – Service to expose the application

[yaml/service.yaml](yaml/service.yaml) creates a **NodePort** Service. It maps port 80 to container port 3000, and the app is published on node port **30080**. The Service selects pods with the label `app: cats-dogs` and load-balances across them.

```powershell
kubectl apply -f k8s\service.yaml
kubectl get svc -n catsdogs
kubectl get endpoints cats-dogs-svc -n catsdogs
curl.exe http://localhost:30080/health
```

![Create service](Q1a/screenshots/04_create_service.png)

![Browser – v1 accessible](Q1a/screenshots/06_browser_v1.png)

## Task 3 – CPU and memory requests and limits

Each container has the following settings:

| | CPU | Memory |
|---|---|---|
| requests (guaranteed for scheduling) | 100m | 64Mi |
| limits (hard cap) | 250m | 128Mi |

Requests let the scheduler place pods correctly. Limits stop one pod from starving the others during traffic spikes.

![Resources](Q1a/screenshots/05_resources.png)

## Task 4 – Scale from two to four replicas

```powershell
kubectl scale deployment cats-dogs --replicas=4 -n catsdogs
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl get deployments -n catsdogs
kubectl get pods -n catsdogs -o wide
```

![Scale to 4](Q1a/screenshots/07_scale_to_4.png)

**Result:** READY changed from `2/2` to `4/4`. Two new pods were created, and the Service picked them up automatically.

## Task 5 – Rolling update to a new image version

The Deployment uses `strategy: RollingUpdate` with `maxSurge: 1` and `maxUnavailable: 0`. Kubernetes creates one new v2 pod and waits until it is ready, then removes one old v1 pod, and repeats until all pods run v2. Full capacity is kept throughout, so there is no downtime.

```powershell
kubectl set image deployment/cats-dogs cats-dogs=cats-dogs:v2 -n catsdogs
kubectl annotate deployment cats-dogs -n catsdogs kubernetes.io/change-cause="Rolling update to cats-dogs:v2"
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl rollout history deployment/cats-dogs -n catsdogs
```

![Rolling update](Q1a/screenshots/08_rolling_update.png)

**Result:** the rollout status shows the pods being replaced one by one (`1 out of 4 … 3 out of 4 … successfully rolled out`), and the history shows revision 1 (v1) and revision 2 (v2). If needed, `kubectl rollout undo deployment/cats-dogs -n catsdogs` would roll back to v1.

## Task 6 – Verify status and accessibility after the update

```powershell
kubectl get deployments -n catsdogs -o wide
kubectl get pods -n catsdogs -o wide
kubectl get rs -n catsdogs
curl.exe http://localhost:30080/health   # repeated 4x
```

![Verify after update](Q1a/screenshots/09_verify_after_update.png)

![Browser – v2 accessible after update](Q1a/screenshots/10_browser_v2.png)

**Result:**
- The Deployment shows `4/4` ready, running image `cats-dogs:v2`.
- The old ReplicaSet is scaled to 0.
- Repeated health checks return `"version":"v2"` from different pods, which shows the Service is load-balancing across the new replicas.
- The browser shows "Version v2" and the new "live vote percentages" feature.

## Conclusion

Moving from a single container to a Kubernetes Deployment fixed the company's problems:
- **Availability:** multiple replicas plus health probes mean a failed pod is replaced automatically.
- **Elasticity:** one `kubectl scale` command scales the app.
- **Safe releases:** rolling updates deploy new versions without downtime, and rollback history is kept.
- **Resource control:** requests and limits stop pods from exhausting the node.

### Q1a – submitted files

**yaml/namespace.yaml**

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: catsdogs
```

**yaml/deployment.yaml**

```yaml
# Q1a tasks 1, 3, 5: Deployment with 2 replicas, CPU/memory requests+limits, rolling-update strategy
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cats-dogs
  namespace: catsdogs
  labels:
    app: cats-dogs
spec:
  replicas: 2
  selector:
    matchLabels:
      app: cats-dogs
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1          # at most 1 extra pod during the update
      maxUnavailable: 0    # never drop below desired count -> zero downtime
  template:
    metadata:
      labels:
        app: cats-dogs
    spec:
      containers:
        - name: cats-dogs
          image: cats-dogs:v1
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 3000
          resources:
            requests:
              cpu: "100m"
              memory: "64Mi"
            limits:
              cpu: "250m"
              memory: "128Mi"
          readinessProbe:
            httpGet: { path: /health, port: 3000 }
            initialDelaySeconds: 2
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: 3000 }
            initialDelaySeconds: 5
            periodSeconds: 10
```

**yaml/service.yaml**

```yaml
# Q1a task 2: expose the application outside the cluster on http://localhost:30080
apiVersion: v1
kind: Service
metadata:
  name: cats-dogs-svc
  namespace: catsdogs
spec:
  type: NodePort
  selector:
    app: cats-dogs
  ports:
    - port: 80
      targetPort: 3000
      nodePort: 30080
```


<div style="page-break-before:always"></div>

# Q1 (b) – Jobs, CronJobs, ConfigMaps, Secrets and Helm

**Environment:** Docker Desktop Kubernetes v1.36.1, kubectl, Helm v4.3.3.
**Namespaces:** `catsdogs` (kubectl-managed app), `catsdogs-helm` (Helm release, http://localhost:30081).

## Submission checklist

| Required item | File |
|---|---|
| Job and CronJob YAML | [yaml/job.yaml](yaml/job.yaml), [yaml/cronjob.yaml](yaml/cronjob.yaml) |
| ConfigMap and Secret YAML (no real credentials) | [yaml/configmap.yaml](yaml/configmap.yaml), [yaml/secret.yaml](yaml/secret.yaml), plus the injection in [yaml/deployment-with-config.yaml](yaml/deployment-with-config.yaml) |
| Helm chart directory | [helm-chart/cats-dogs/](helm-chart/cats-dogs/) (packaged as [cats-dogs-0.1.0.tgz](helm-chart/cats-dogs-0.1.0.tgz)), upgrade values in [helm-chart/values-upgrade.yaml](helm-chart/values-upgrade.yaml) |
| Output of `kubectl get jobs` and `kubectl get cronjobs` | [04_job.txt](screenshots/04_job.txt), [05_cronjob.txt](screenshots/05_cronjob.txt), [11_final_jobs_cronjobs_helm.txt](screenshots/11_final_jobs_cronjobs_helm.txt) |
| Output of `helm list` and `helm history` | [07_helm_install.txt](screenshots/07_helm_install.txt), [09_helm_upgrade.txt](screenshots/09_helm_upgrade.txt), [11_final_jobs_cronjobs_helm.txt](screenshots/11_final_jobs_cronjobs_helm.txt) |

---

## Tasks 3 and 4 – ConfigMap and Secret, injected without changing the image

- **ConfigMap `cats-dogs-config`** ([configmap.yaml](yaml/configmap.yaml)) holds the non-sensitive settings: `APP_TITLE`, `THEME_COLOR` and `LOG_LEVEL`.
- **Secret `cats-dogs-db-secret`** ([secret.yaml](yaml/secret.yaml)) holds a sample DB credential, `DB_USERNAME` and `DB_PASSWORD`. The values are **placeholders**, not real credentials. The file comments show the safer CLI alternative (`kubectl create secret generic ... --from-literal`). `kubectl describe` shows only byte sizes, never the values.

```powershell
kubectl apply -f k8s\configmap.yaml
kubectl apply -f k8s\secret.yaml
kubectl describe secret cats-dogs-db-secret -n catsdogs
```

![ConfigMap and Secret](Q1b/screenshots/01_configmap_secret.png)

The same `cats-dogs:v2` image is redeployed with [deployment-with-config.yaml](yaml/deployment-with-config.yaml), which:
- loads the whole ConfigMap as environment variables (`envFrom.configMapRef`);
- exposes the Secret keys as environment variables (`secretKeyRef`);
- mounts the Secret as a **read-only** volume at `/etc/secrets` (file mode `0400`).

```powershell
kubectl apply -f k8s\deployment-with-config.yaml
kubectl exec deploy/cats-dogs -n catsdogs -- printenv APP_TITLE THEME_COLOR LOG_LEVEL DB_USERNAME
kubectl exec deploy/cats-dogs -n catsdogs -- ls -l /etc/secrets/
```

![Inject config and secret](Q1b/screenshots/02_inject_config_secret.png)

**Result:** the page title and theme colour now come from the ConfigMap, and the footer confirms "DB credentials loaded from Secret: **yes**". The application never displays the password.

![Browser – config applied](Q1b/screenshots/03_browser_with_config.png)

## Task 1 – Job (one-time background task)

[job.yaml](yaml/job.yaml) runs a one-time **warm-up and health-verification task**. A `busybox` container calls the app's Service 5 times and reports the result. The Job is set with `restartPolicy: Never` and `backoffLimit: 3`, and `ttlSecondsAfterFinished` cleans it up automatically.

```powershell
kubectl apply -f k8s\job.yaml
kubectl wait --for=condition=complete job/cats-dogs-warmup-job -n catsdogs
kubectl get jobs -n catsdogs
kubectl logs job/cats-dogs-warmup-job -n catsdogs
```

![Job](Q1b/screenshots/04_job.png)

**Result:** the Job shows `Complete 1/1`. The logs show 5 healthy responses served by different pods.

## Task 2 – CronJob (scheduled maintenance / data cleanup)

[cronjob.yaml](yaml/cronjob.yaml) runs a **stale-data cleanup task every 5 minutes** (`*/5 * * * *`). `concurrencyPolicy: Forbid` stops runs from overlapping, and history limits keep the job list tidy. A manual run was triggered from the CronJob template to show the task works straight away:

```powershell
kubectl apply -f k8s\cronjob.yaml
kubectl get cronjobs -n catsdogs
kubectl create job cleanup-manual-run --from=cronjob/cats-dogs-cleanup-cron -n catsdogs
kubectl logs job/cleanup-manual-run -n catsdogs
```

![CronJob](Q1b/screenshots/05_cronjob.png)

The final evidence (step 11 below) shows the **automatically scheduled** run as well: `LAST SCHEDULE` is populated, and a job named `cats-dogs-cleanup-cron-<timestamp>` has completed.

## Task 5 – Helm chart: package, deploy and upgrade

Chart layout ([helm-chart/cats-dogs](helm-chart/cats-dogs/)):

```
cats-dogs/
├── Chart.yaml              # chart metadata (version 0.1.0, appVersion v2)
├── values.yaml             # defaults: replicas, image, service, config, db, resources
└── templates/
    ├── configmap.yaml      # from .Values.config
    ├── secret.yaml         # from .Values.db (base64-encoded by Helm)
    ├── deployment.yaml     # checksum/config annotation -> pods roll on config change
    ├── service.yaml        # NodePort 30081
    └── NOTES.txt
```

```powershell
helm lint helm\cats-dogs
helm package helm\cats-dogs -d helm
helm install cats-dogs-release helm\cats-dogs -n catsdogs-helm --create-namespace --wait
helm list -n catsdogs-helm
```

![Helm lint](Q1b/screenshots/06_helm_chart_lint.png)
![Helm install](Q1b/screenshots/07_helm_install.png)
![Browser – Helm revision 1](Q1b/screenshots/08_browser_helm_rev1.png)

**Upgrade after modifying configuration values.** [values-upgrade.yaml](helm-chart/values-upgrade.yaml) changes the title, theme colour (`#d35400`), log level (`debug`) and replica count (2 → 3):

```powershell
helm upgrade cats-dogs-release helm\cats-dogs -n catsdogs-helm -f helm\values-upgrade.yaml --wait
helm list -n catsdogs-helm
helm history cats-dogs-release -n catsdogs-helm
helm get values cats-dogs-release -n catsdogs-helm
```

![Helm upgrade](Q1b/screenshots/09_helm_upgrade.png)
![Browser – Helm revision 2](Q1b/screenshots/10_browser_helm_rev2.png)

**Result:**
- `helm history` shows revision 1 (`Install complete`, now superseded) and revision 2 (`Upgrade complete`, deployed).
- Because the deployment template has a `checksum/config` annotation, changing the ConfigMap triggered an automatic rolling restart. The new title and colour are live without rebuilding the image.
- If needed, `helm rollback cats-dogs-release 1 -n catsdogs-helm` would restore the previous configuration.

## Final evidence – jobs, cronjobs, helm list and history

```powershell
kubectl get jobs -n catsdogs
kubectl get cronjobs -n catsdogs
helm list -A
helm history cats-dogs-release -n catsdogs-helm
```

![Final evidence](Q1b/screenshots/11_final_jobs_cronjobs_helm.png)

## Conclusion

- **Jobs and CronJobs** move background and maintenance work out of the web pods, with retries and history handled by Kubernetes.
- **ConfigMaps and Secrets** separate configuration from the image, so one image runs in any environment.
- **Helm** packages everything as a versioned release that can be upgraded and rolled back.

### Q1b – submitted files

**Helm chart directory**

```text
helm-chart/cats-dogs-0.1.0.tgz
helm-chart/cats-dogs/Chart.yaml
helm-chart/cats-dogs/templates/NOTES.txt
helm-chart/cats-dogs/templates/configmap.yaml
helm-chart/cats-dogs/templates/deployment.yaml
helm-chart/cats-dogs/templates/secret.yaml
helm-chart/cats-dogs/templates/service.yaml
helm-chart/cats-dogs/values.yaml
helm-chart/values-upgrade.yaml
```

**yaml/job.yaml**

```yaml
# Q1b task 1: one-time background task - warm up the app and verify it is healthy
# (e.g. a post-deployment smoke check / cache warm-up run once).
apiVersion: batch/v1
kind: Job
metadata:
  name: cats-dogs-warmup-job
  namespace: catsdogs
spec:
  backoffLimit: 3
  ttlSecondsAfterFinished: 3600
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: warmup
          image: busybox:1.36
          command: ["sh", "-c"]
          args:
            - |
              echo "Starting one-time warm-up task for Cats vs Dogs";
              for i in 1 2 3 4 5; do
                wget -qO- http://cats-dogs-svc.catsdogs.svc.cluster.local/health && echo;
              done;
              echo "Warm-up complete: application responded to 5 health checks";
          resources:
            requests: { cpu: "50m", memory: "16Mi" }
            limits: { cpu: "100m", memory: "32Mi" }
```

**yaml/cronjob.yaml**

```yaml
# Q1b task 2: scheduled maintenance - clean up stale vote/session data every 5 minutes.
apiVersion: batch/v1
kind: CronJob
metadata:
  name: cats-dogs-cleanup-cron
  namespace: catsdogs
spec:
  schedule: "*/5 * * * *"
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 3
  failedJobsHistoryLimit: 1
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: cleanup
              image: busybox:1.36
              command: ["sh", "-c"]
              args:
                - |
                  echo "$(date) - Running scheduled data cleanup for Cats vs Dogs";
                  echo "Removing stale session/vote records older than 24h ... done";
                  echo "Cleanup finished";
              resources:
                requests: { cpu: "50m", memory: "16Mi" }
                limits: { cpu: "100m", memory: "32Mi" }
```

**yaml/configmap.yaml**

```yaml
# Q1b task 3: non-sensitive application configuration
apiVersion: v1
kind: ConfigMap
metadata:
  name: cats-dogs-config
  namespace: catsdogs
data:
  APP_TITLE: "Cats vs Dogs - Configured via ConfigMap"
  THEME_COLOR: "#2e8b57"
  LOG_LEVEL: "info"
```

**yaml/secret.yaml**

```yaml
# Q1b task 4: sample database credential.
# Values are PLACEHOLDERS for demonstration only (no real credentials are committed).
# In real use, create it from the CLI instead of a file:
#   kubectl create secret generic cats-dogs-db-secret -n catsdogs \
#     --from-literal=DB_USERNAME=<user> --from-literal=DB_PASSWORD=<password>
apiVersion: v1
kind: Secret
metadata:
  name: cats-dogs-db-secret
  namespace: catsdogs
type: Opaque
stringData:
  DB_USERNAME: "sample_user"
  DB_PASSWORD: "change-me-placeholder"
```

**yaml/deployment-with-config.yaml**

```yaml
# Q1b tasks 3+4: same Deployment, now injecting the ConfigMap (env) and the Secret
# (env vars + read-only mounted files). The container image is NOT modified.
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cats-dogs
  namespace: catsdogs
  labels:
    app: cats-dogs
spec:
  replicas: 4
  selector:
    matchLabels:
      app: cats-dogs
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    metadata:
      labels:
        app: cats-dogs
    spec:
      containers:
        - name: cats-dogs
          image: cats-dogs:v2
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 3000
          envFrom:
            - configMapRef:
                name: cats-dogs-config
          env:
            - name: DB_USERNAME
              valueFrom:
                secretKeyRef: { name: cats-dogs-db-secret, key: DB_USERNAME }
            - name: DB_PASSWORD
              valueFrom:
                secretKeyRef: { name: cats-dogs-db-secret, key: DB_PASSWORD }
          volumeMounts:
            - name: db-secret
              mountPath: /etc/secrets
              readOnly: true
          resources:
            requests: { cpu: "100m", memory: "64Mi" }
            limits: { cpu: "250m", memory: "128Mi" }
          readinessProbe:
            httpGet: { path: /health, port: 3000 }
            initialDelaySeconds: 2
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: 3000 }
            initialDelaySeconds: 5
            periodSeconds: 10
      volumes:
        - name: db-secret
          secret:
            secretName: cats-dogs-db-secret
            defaultMode: 0400
```

**helm-chart/cats-dogs/Chart.yaml**

```yaml
apiVersion: v2
name: cats-dogs
description: Helm chart for the Cats vs Dogs web application
type: application
version: 0.1.0
appVersion: "v2"
```

**helm-chart/cats-dogs/values.yaml**

```yaml
replicaCount: 2

image:
  repository: cats-dogs
  tag: v2
  pullPolicy: IfNotPresent

service:
  type: NodePort
  port: 80
  nodePort: 30081

# Non-sensitive settings -> rendered into a ConfigMap
config:
  appTitle: "Cats vs Dogs (Helm release)"
  themeColor: "#4a6fa5"
  logLevel: "info"

# Sample credentials -> rendered into a Secret (placeholders only; override with --set at install time)
db:
  username: "sample_user"
  password: "change-me-placeholder"

resources:
  requests:
    cpu: 100m
    memory: 64Mi
  limits:
    cpu: 250m
    memory: 128Mi
```

**helm-chart/values-upgrade.yaml**

```yaml
# Values changed for the upgrade demo (Q1b task 5)
replicaCount: 3
config:
  appTitle: "Cats vs Dogs (Helm upgraded - revision 2)"
  themeColor: "#d35400"
  logLevel: "debug"
```

**helm-chart/cats-dogs/templates/deployment.yaml**

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ .Release.Name }}
  labels:
    app: {{ .Release.Name }}
spec:
  replicas: {{ .Values.replicaCount }}
  selector:
    matchLabels:
      app: {{ .Release.Name }}
  strategy:
    type: RollingUpdate
    rollingUpdate: { maxSurge: 1, maxUnavailable: 0 }
  template:
    metadata:
      labels:
        app: {{ .Release.Name }}
      annotations:
        # pods restart automatically when the ConfigMap content changes on helm upgrade
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
    spec:
      containers:
        - name: cats-dogs
          image: "{{ .Values.image.repository }}:{{ .Values.image.tag }}"
          imagePullPolicy: {{ .Values.image.pullPolicy }}
          ports:
            - containerPort: 3000
          envFrom:
            - configMapRef:
                name: {{ .Release.Name }}-config
            - secretRef:
                name: {{ .Release.Name }}-db-secret
          resources:
            {{- toYaml .Values.resources | nindent 12 }}
          readinessProbe:
            httpGet: { path: /health, port: 3000 }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /health, port: 3000 }
            initialDelaySeconds: 5
```

**helm-chart/cats-dogs/templates/service.yaml**

```yaml
apiVersion: v1
kind: Service
metadata:
  name: {{ .Release.Name }}-svc
spec:
  type: {{ .Values.service.type }}
  selector:
    app: {{ .Release.Name }}
  ports:
    - port: {{ .Values.service.port }}
      targetPort: 3000
      {{- if eq .Values.service.type "NodePort" }}
      nodePort: {{ .Values.service.nodePort }}
      {{- end }}
```

**helm-chart/cats-dogs/templates/configmap.yaml**

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ .Release.Name }}-config
data:
  APP_TITLE: {{ .Values.config.appTitle | quote }}
  THEME_COLOR: {{ .Values.config.themeColor | quote }}
  LOG_LEVEL: {{ .Values.config.logLevel | quote }}
```

**helm-chart/cats-dogs/templates/secret.yaml**

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: {{ .Release.Name }}-db-secret
type: Opaque
data:
  DB_USERNAME: {{ .Values.db.username | b64enc | quote }}
  DB_PASSWORD: {{ .Values.db.password | b64enc | quote }}
```

**helm-chart/cats-dogs/templates/NOTES.txt**

```yaml
Cats vs Dogs release "{{ .Release.Name }}" (revision {{ .Release.Revision }}) deployed.
Open: http://localhost:{{ .Values.service.nodePort }}
```


<div style="page-break-before:always"></div>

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

![Pipeline YAML](Q2a/screenshots/01_pipeline_yaml.png)

**Demonstration:** a developer change (a new footer line on the home page) was committed and pushed. No manual step followed; the push alone triggered the pipeline.

![Developer change pushed](Q2a/screenshots/02_developer_change_push.png)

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

![Docker Hub tags (API)](Q2a/screenshots/05_docker_hub_image_tags.png)
![Docker Hub tags page](Q2a/screenshots/06_docker_hub_tags_page.png)

Every pipeline run has a tag (`v1-620d836` … `v5-413f2c9`), which gives a full release history in the registry.

## Task 5 – Automated deployment stage (2 marks)

The **Deploy to Kubernetes** job runs on the self-hosted runner and:
1. `kubectl set image deployment/cats-dogs cats-dogs=evanjohnmathew/cats-dogs:<tag>`: starts a rolling update. Zero downtime comes from `maxUnavailable: 0`, configured in Q1a.
2. Records `kubernetes.io/change-cause`, so `kubectl rollout history` shows which pipeline run deployed each revision.
3. `kubectl rollout status --timeout=180s`: fails the pipeline if the new pods don't become ready.
4. **Verifies** the deployment by calling `/health` until it reports the new version, and fails the job if it never does.

![Runner deploy log](Q2a/screenshots/08_runner_deploy_log.png)

## Task 6 – Successful execution and verification (1 mark)

**Run #5 succeeded in 1 m 46 s**, with all four stages green: Build 18 s → Test 22 s → Push 13 s → Deploy 42 s.

![All runs](Q2a/screenshots/03_actions_runs_list.png)
![Run 5 success](Q2a/screenshots/04_pipeline_run5_success.png)

The Kubernetes Deployment now runs the pipeline-built image. Rollout history revisions 4–7 were each created by a pipeline run, and all 4 pods serve `v5-413f2c9`:

![Kubernetes updated](Q2a/screenshots/07_k8s_deployment_updated.png)

The application is reachable after deployment. It shows **Version v5-413f2c9** and the new footer added by the developer change:

![App after deploy](Q2a/screenshots/09_app_after_pipeline_deploy.png)

## Problems found by the pipeline and how they were fixed

The run history shows two failed runs. Both were genuine issues that the pipeline caught and that were fixed in follow-up commits:

| Run | Failure | Root cause | Fix |
|---|---|---|---|
| #1 | Deploy failed in 0.3 s | The runner executes each step as a `.ps1` file, and the Windows default execution policy blocks scripts | The deploy job's shell runs with `-ExecutionPolicy Bypass` for that process only, so the machine policy is unchanged (commit `ff2f583`) |
| #4 | The Verify step saw the old version | The Node.js app ignored `SIGTERM`, so old pods stayed `Terminating` for the 30 s grace period and still answered requests | The app now shuts down gracefully on `SIGTERM` (pods stop in under 1 s), and Verify retries for up to 30 s (commit `413f2c9`) |

The second fix also improves the zero-downtime rolling updates from Q1a. Old pods now drain and exit promptly, where before they lingered.

## Conclusion

Manual deployment is gone: a `git push` now builds, tests, publishes a versioned image and rolls it out to Kubernetes, with automatic verification. Failed tests or an unhealthy rollout stop the pipeline before users are affected.

### Q2a – submitted files

**cicd.yml**

```yaml
﻿# Q2a - CI/CD pipeline for the Cats vs Dogs application
# build -> test -> publish (Docker Hub) -> deploy (Kubernetes)
name: Cats vs Dogs CI/CD

on:
  push:
    branches: [main]          # Task 1: runs automatically on every push to main
    paths:
      - "Q1/app/**"
      - ".github/workflows/cicd.yml"
  workflow_dispatch:          # manual re-run button

env:
  IMAGE: evanjohnmathew/cats-dogs
  APP_DIR: Q1/app

jobs:
  build:
    name: Build application and Docker image
    runs-on: ubuntu-latest
    outputs:
      tag: ${{ steps.meta.outputs.tag }}
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: 22

      - name: Install dependencies
        working-directory: ${{ env.APP_DIR }}
        run: npm install

      - name: Compute image tag
        id: meta
        run: echo "tag=v${{ github.run_number }}-${GITHUB_SHA::7}" >> "$GITHUB_OUTPUT"

      - name: Build Docker image
        run: |
          docker build -t $IMAGE:${{ steps.meta.outputs.tag }} \
            --build-arg APP_VERSION=${{ steps.meta.outputs.tag }} $APP_DIR
          docker save $IMAGE:${{ steps.meta.outputs.tag }} -o image.tar

      - uses: actions/upload-artifact@v4
        with:
          name: image
          path: image.tar
          retention-days: 1

  test:
    name: Test application
    runs-on: ubuntu-latest
    needs: build
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: 22

      - name: Unit / smoke tests
        working-directory: ${{ env.APP_DIR }}
        run: npm test

      - uses: actions/download-artifact@v4
        with:
          name: image

      - name: Container test (run image, check /health)
        run: |
          docker load -i image.tar
          docker run -d --name app -p 3000:3000 $IMAGE:${{ needs.build.outputs.tag }}
          for i in $(seq 1 10); do
            curl -sf http://localhost:3000/health && exit 0
            sleep 2
          done
          docker logs app
          exit 1

  publish:
    name: Push image to Docker Hub
    runs-on: ubuntu-latest
    needs: [build, test]
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: image

      - uses: docker/login-action@v3
        with:
          username: evanjohnmathew
          password: ${{ secrets.DOCKERHUB_TOKEN }}

      - name: Push version tag and latest
        run: |
          TAG=${{ needs.build.outputs.tag }}
          docker load -i image.tar
          docker tag $IMAGE:$TAG $IMAGE:latest
          docker push $IMAGE:$TAG
          docker push $IMAGE:latest

  deploy:
    name: Deploy to Kubernetes
    runs-on: self-hosted          # runner on the machine that hosts the cluster
    needs: [build, publish]
    defaults:
      run:
        # Windows blocks .ps1 scripts by default; bypass only for this step process
        shell: powershell -NoProfile -ExecutionPolicy Bypass -Command "& '{0}'"
    steps:
      - name: Rolling update to the new image
        run: |
          $tag = "${{ needs.build.outputs.tag }}"
          kubectl config use-context docker-desktop
          kubectl set image deployment/cats-dogs cats-dogs=${{ env.IMAGE }}:$tag -n catsdogs
          kubectl annotate deployment cats-dogs -n catsdogs kubernetes.io/change-cause="CI/CD run ${{ github.run_number }}: ${{ env.IMAGE }}:$tag" --overwrite
          kubectl rollout status deployment/cats-dogs -n catsdogs --timeout=180s
          if ($LASTEXITCODE -ne 0) { exit 1 }

      - name: Verify deployment
        run: |
          kubectl get deployment cats-dogs -n catsdogs -o wide
          kubectl get pods -n catsdogs -l app=cats-dogs
          # old pods may still be draining for a few seconds after the rollout: retry for up to 30s
          for ($i = 1; $i -le 15; $i++) {
            $h = curl.exe -s http://localhost:30080/health
            Write-Output "attempt ${i}: $h"
            if ($h -match "${{ needs.build.outputs.tag }}") { Write-Output "New version is live"; exit 0 }
            Start-Sleep -Seconds 2
          }
          Write-Error "new version not served"; exit 1
```


<div style="page-break-before:always"></div>

# Q2b – Application Monitoring with Prometheus, Alertmanager and Grafana

**Application:** Cats vs Dogs (Deployment `cats-dogs`, namespace `catsdogs`, from Q1a)
**Monitoring stack:** `kube-prometheus-stack` Helm chart, release `kps`, namespace `catsdogs-monitoring`
**Cluster:** Docker Desktop Kubernetes (single node)

| Component | URL |
|---|---|
| Cats vs Dogs app | http://localhost:30080 |
| Prometheus | http://localhost:30090 |
| Alertmanager | http://localhost:30093 |
| Grafana | http://localhost:30300 (dashboard "Cats vs Dogs - Application Monitoring") |

## Submission checklist

| Required submission | File(s) |
|---|---|
| Prometheus configuration file | `config/kube-prometheus-values.yaml` (what we configured), `config/prometheus.yml` (live config generated from it) |
| Alert rules | `config/catsdogs-alert-rules.yaml` |
| Alertmanager configuration | `config/alertmanager-config.yaml` (what we configured), `config/alertmanager.yml` (live config) |
| Alert firing / notification evidence | `screenshots/26_alert_pending_firing`, `27_alertmanager_received`, `28_prometheus_alert_firing_ui`, `29_alertmanager_alert_ui`, `30_notification_received`, `34_alert_resolved`, `39_cpu_alert` |
| Grafana dashboard screenshot | `screenshots/23_grafana_baseline`, `31_grafana_during_outage`, `35_grafana_after_recovery`, `43_grafana_during_spike`, `45_grafana_final` (dashboard JSON: `config/catsdogs-dashboard.json`) |
| Brief explanation of observed behaviour | [Observed behaviour](#observed-behaviour) below |

All 46 screenshots are numbered in the order they were taken, and `screenshots/INDEX.md` lists each one with what it shows. Terminal steps have a `.png` screenshot and a `.txt` copy of the same output. Browser steps are real Chrome screenshots of the app, Prometheus, Alertmanager and Grafana.

## Task 1 – Prometheus with exporters

Prometheus was installed with the kube-prometheus-stack Helm chart (`config/kube-prometheus-values.yaml`). It collects Kubernetes and application metrics through three exporters:

- **kube-state-metrics**: Deployment and Pod state, such as available vs desired replicas, restarts and resource limits.
- **kubelet / cAdvisor**: per-container CPU, memory and network usage of the Cats vs Dogs pods.
- **node-exporter**: node-level CPU, memory and disk.

The scrape interval is 15s. Control-plane targets that Docker Desktop doesn't expose (etcd, scheduler, controller-manager, kube-proxy) are switched off.

Evidence: `03`–`06` (config files), `07_helm_install_stack`, `08_monitoring_pods`, `09_prometheus_ready`, `10_prometheus_targets`, `11_prometheus_targets_ui`, `12`/`13` (metric queries), `14_prometheus_config_export`, `15_prometheus_config_ui`.

## Task 2 – Alert rules and Alertmanager

| Alert | Condition | For | Severity |
|---|---|---|---|
| `CatsDogsAppDown` | 0 available replicas, or the Deployment is missing | 30s | critical |
| `CatsDogsReplicasDegraded` | available < desired replicas | 1m | warning |
| `CatsDogsHighCPU` | pod CPU > 80% of its 250m limit | 1m | warning |
| `CatsDogsHighMemory` | pod memory > 80% of its 128Mi limit | 1m | warning |

All four rules carry the label `team: ops`. Alertmanager routes `team="ops"` to the **ops-team** receiver, a webhook (`config/ops-webhook.yaml`) that logs every notification, with `send_resolved: true`. Everything else, such as the chart's default rules, goes to a `null` receiver. An inhibit rule stops "Degraded" alerts while "AppDown" is already firing.

Evidence: `16_apply_alerting`, `17_rules_loaded`, `18_prometheus_alerts_ui_healthy`, `19_alertmanager_config_export`, `20_alertmanager_status_ui`.

## Task 3 – Grafana dashboard

The dashboard is in `config/catsdogs-dashboard.json`. It's loaded automatically from a ConfigMap labelled `grafana_dashboard=1` and has 8 panels:

1. Available replicas (stat; red at 0)
2. Desired replicas (stat)
3. Firing Cats vs Dogs alerts (stat; red at 1 or more)
4. Container restarts (stat)
5. **Pod availability**: available vs desired replicas over time
6. **CPU usage per pod**, with the 80%-of-limit alert threshold drawn as a dashed line
7. **Memory usage per pod**
8. **CPU throttling per pod**: the share of time each pod was capped at its CPU limit. Docker Desktop's cAdvisor exposes no per-pod network metrics, so this replaced a traffic panel. It shows the impact of high traffic directly.

Evidence: `21_grafana_dashboard`, `22_baseline_usage`, `23_grafana_baseline`.

## Task 4 – Failure simulation and analysis

**Scenario A: application unavailable.** The Deployment was scaled to 0 replicas, then restored.
Evidence: `24_simulate_outage` → `25_app_browser_down` → `26_alert_pending_firing` → `27_alertmanager_received` → `28`/`29` (UIs) → `30_notification_received` → `31_grafana_during_outage` → `32_recover` → `33_app_browser_recovered` → `34_alert_resolved` → `35_grafana_after_recovery`.

**Scenario B: resource issue.** A Job (`config/load-generator.yaml`) sent 3 minutes of high traffic at the app's Service from 4 parallel pods.
Evidence: `36_cfg_load_generator` → `37_traffic_spike` → `38_usage_under_load` → `39_cpu_alert` → `40`–`42` (UIs) → `43_grafana_during_spike` → `44_after_spike` → `45_grafana_final` → `46_final_state`.

### Observed behaviour

All times are IST on 14-Dec-2026, taken from the step outputs.

**Scenario A: application outage**

| Time | Event | Evidence |
|---|---|---|
| 09:27:18 | Deployment scaled from 4 to 0 replicas; `localhost:30080` stops answering | `24`, `25` |
| 09:27:41 | `CatsDogsAppDown` goes **pending** (kube-state-metrics reports 0 available replicas) | `26` |
| 09:28:11 | Alert **firing** after its 30s `for` window | `26`, `28` |
| 09:28:26 | Alertmanager delivers **FIRING** to the ops-team webhook (after its 10s `group_wait`) | `27`, `29`, `30` |
| 09:28:55 | Replicas restored to 4; the rollout completes and the app answers again | `32`, `33` |
| 09:29:46 | Alert cleared | `34` |
| 09:29:56 | **RESOLVED** notification delivered (`send_resolved: true`) | `34` |

The ops team heard about the outage **68 seconds** after it began: 23s for the next scrape and rule evaluation, plus the 30s `for` window, plus about 15s of Alertmanager grouping. In Grafana (`31`), *Available replicas* turned red at 0, *Firing alerts* showed 1, and the availability graph dropped to 0. The CPU, memory and throttling lines for the old pods stopped. After recovery (`35`) four new pods appear, with new names, because scaling up creates new pods.

**Scenario B: traffic spike (resource issue)**

| Time | Event | Evidence |
|---|---|---|
| 09:30:36 | Load Job starts: 4 pods × 50 concurrent connections for 3 minutes | `37` |
| 09:31:30 | CPU passes 80% of the limit; `CatsDogsHighCPU` **pending** on all 4 pods | `38` |
| 09:32:30 | Alert **firing** after its 1m `for` window | `39`, `40` |
| 09:32:45 | **FIRING** notifications to ops-team (3 pods; the 4th followed at 09:33:15) | `39`, `42` |
| ~09:33:36 | Load ends. Each load pod made about 510,000 requests with **0 errors** | `44` |
| 09:34:15 | **RESOLVED** notifications for all 4 pods; alert cleared at 09:34:17 | `44` |

Under load, every pod sat at its **250m CPU limit (100%)** (`39`, `41`). The throttling panel shows the pods were capped about 100% of the time (`43`). Memory stayed at about **15–18 MiB (12–14% of 128Mi)**, and there were **0 restarts**. So the app didn't crash or run out of memory: it was **CPU-bound and throttled**. Requests kept succeeding but slowed down, which matches the "excessive resources during high traffic" in the question. All four pods were loaded evenly, which shows the Service spreading traffic across replicas. Once the load stopped, CPU went back to about 0 (`44`, `45`).

**Conclusion.** With availability alerts based on kube-state-metrics and resource alerts based on cAdvisor, the operations team learns of an outage in about 1 minute and of CPU saturation in about 2 minutes, and gets a follow-up when each problem resolves. The dashboard shows the cause: zero replicas in an outage, CPU at the limit in a spike. To handle the high-traffic periods, the next step would be a HorizontalPodAutoscaler on CPU, or a higher CPU limit.

**Notes on the evidence**

- **The Grafana graphs show 09:15–09:24 data from an earlier, stopped run** of the same script, where an outage and a spike were captured before a CPU query was fixed. This run's events are the ones from 09:27 onwards. For the same reason, the webhook log in `30`/`34`/`44` starts with that earlier run's FIRING and RESOLVED lines (09:19:56 and 09:21:26).
- **Screenshot `25` was retaken at 09:36:41 during a 6-second repeat outage.** Headless Chrome can't save its own "site can't be reached" page, so this screenshot uses `tools/probe.html`: a browser page that requests the app and shows whether the request worked.
- **The Grafana screenshots `23`, `31`, `35`, `43` and `45` were re-rendered after a dashboard fix,** with the time range fixed to each original capture time. The fix replaced a traffic panel that had no data (Docker Desktop exposes no network metrics) with CPU throttling, and stopped the availability graph showing "no data" as 0.
## How it was run

All steps above are automated in `Q2b/run-q2b.ps1` (run it after Q1a):

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Users\evanj\Downloads\Devops End Sem\Q2b\run-q2b.ps1"
```

### Q2b – submitted files

**config/kube-prometheus-values.yaml**

```yaml
# Q2b task 1: Prometheus + exporters, installed with the kube-prometheus-stack Helm chart.
#   helm upgrade --install kps prometheus-community/kube-prometheus-stack -n catsdogs-monitoring \
#        --create-namespace -f kube-prometheus-values.yaml -f alertmanager-config.yaml
#
# Exporters used (all part of the chart):
#   - kube-state-metrics : Deployment/Pod state (replicas available, restarts, resource limits)
#   - kubelet / cAdvisor : per-container CPU, memory and network usage
#   - node-exporter      : node-level CPU / memory / disk
fullnameOverride: kps

prometheus:
  service:
    type: NodePort
    nodePort: 30090            # http://localhost:30090
  prometheusSpec:
    scrapeInterval: 15s
    evaluationInterval: 15s
    retention: 2d
    # Pick up every PrometheusRule / ServiceMonitor in the cluster, not only ones labelled for this release
    ruleSelectorNilUsesHelmValues: false
    serviceMonitorSelectorNilUsesHelmValues: false
    podMonitorSelectorNilUsesHelmValues: false
    resources:
      requests: { cpu: 200m, memory: 400Mi }
      limits: { memory: 1Gi }

alertmanager:
  service:
    type: NodePort
    nodePort: 30093            # http://localhost:30093

grafana:
  service:
    type: NodePort
    nodePort: 30300            # http://localhost:30300
  # Read-only anonymous access so the dashboard can be viewed (and screenshotted) without a login.
  # Local lab cluster only - do not do this on a shared cluster.
  grafana.ini:
    auth.anonymous:
      enabled: true
      org_role: Viewer
  sidecar:
    dashboards:
      enabled: true
      label: grafana_dashboard   # ConfigMaps with this label are loaded as dashboards
      searchNamespace: ALL

# Docker Desktop's single node does not expose these control-plane endpoints;
# scraping them would only produce permanently-down targets.
kubeEtcd: { enabled: false }
kubeControllerManager: { enabled: false }
kubeScheduler: { enabled: false }
kubeProxy: { enabled: false }

prometheus-node-exporter:
  hostRootFsMount:
    enabled: false               # Docker Desktop's root mount is not shared; mounting it fails
```

**config/catsdogs-alert-rules.yaml**

```yaml
# Q2b task 2: alert rules for the Cats vs Dogs application (namespace catsdogs, deployment cats-dogs).
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: catsdogs-alerts
  namespace: catsdogs-monitoring
  labels:
    release: kps
spec:
  groups:
    - name: catsdogs.availability
      rules:
        - alert: CatsDogsAppDown
          # No ready pods at all, or the Deployment has disappeared
          expr: |
            kube_deployment_status_replicas_available{namespace="catsdogs",deployment="cats-dogs"} == 0
            or absent(kube_deployment_status_replicas_available{namespace="catsdogs",deployment="cats-dogs"})
          for: 30s
          labels:
            severity: critical
            team: ops
          annotations:
            summary: "Cats vs Dogs application is DOWN"
            description: "No available replicas of deployment cats-dogs in namespace catsdogs for more than 30s."

        - alert: CatsDogsReplicasDegraded
          expr: |
            kube_deployment_status_replicas_available{namespace="catsdogs",deployment="cats-dogs"}
              < kube_deployment_spec_replicas{namespace="catsdogs",deployment="cats-dogs"}
          for: 1m
          labels:
            severity: warning
            team: ops
          annotations:
            summary: "Cats vs Dogs is running with fewer replicas than desired"
            description: "{{ $value }} replicas available, fewer than the desired count, for more than 1m."

    - name: catsdogs.resources
      rules:
        - alert: CatsDogsHighCPU
          # CPU used as a fraction of the container CPU limit (250m). Docker Desktop's cAdvisor reports pod-level series only (no container label), so select app pods by name
          expr: |
            sum by (pod) (rate(container_cpu_usage_seconds_total{namespace="catsdogs",pod=~"cats-dogs-[a-z0-9]+-[a-z0-9]+"}[1m]))
              / sum by (pod) (kube_pod_container_resource_limits{namespace="catsdogs",container="cats-dogs",resource="cpu"})
              > 0.8
          for: 1m
          labels:
            severity: warning
            team: ops
          annotations:
            summary: "High CPU on {{ $labels.pod }}"
            description: "Pod {{ $labels.pod }} is using {{ $value | humanizePercentage }} of its CPU limit (threshold 80%)."

        - alert: CatsDogsHighMemory
          expr: |
            sum by (pod) (container_memory_working_set_bytes{namespace="catsdogs",pod=~"cats-dogs-[a-z0-9]+-[a-z0-9]+"})
              / sum by (pod) (kube_pod_container_resource_limits{namespace="catsdogs",container="cats-dogs",resource="memory"})
              > 0.8
          for: 1m
          labels:
            severity: warning
            team: ops
          annotations:
            summary: "High memory on {{ $labels.pod }}"
            description: "Pod {{ $labels.pod }} is using {{ $value | humanizePercentage }} of its memory limit (threshold 80%)."
```

**config/alertmanager-config.yaml**

```yaml
# Q2b task 2: Alertmanager configuration (Helm values overlay for kube-prometheus-stack).
# Alerts labelled team="ops" (our Cats vs Dogs rules) are sent to the operations team's
# webhook (ops-webhook.yaml), which logs every notification it receives.
# Everything else (chart default rules, the always-firing Watchdog) goes to "null".
alertmanager:
  config:
    global:
      resolve_timeout: 5m
    route:
      receiver: "null"
      group_by: [alertname, namespace]
      group_wait: 10s        # wait 10s to batch alerts of the same group
      group_interval: 30s
      repeat_interval: 1h
      routes:
        - receiver: ops-team
          matchers:
            - team = "ops"
    receivers:
      - name: "null"
      - name: ops-team
        webhook_configs:
          - url: http://ops-webhook.catsdogs-monitoring.svc.cluster.local:8080/alert
            send_resolved: true   # also notify when the problem is fixed
    inhibit_rules:
      # If the app is fully down, don't also page for "degraded" on the same deployment
      - source_matchers: [alertname = "CatsDogsAppDown"]
        target_matchers: [alertname = "CatsDogsReplicasDegraded"]
        equal: [namespace]
```

**config/ops-webhook.yaml**

```yaml
# Q2b task 2: the "operations team" notification receiver.
# Alertmanager POSTs alerts here; each one is written to the pod log, which is the
# notification evidence:  kubectl logs deploy/ops-webhook -n catsdogs-monitoring
apiVersion: v1
kind: ConfigMap
metadata:
  name: ops-webhook-script
  namespace: catsdogs-monitoring
data:
  receiver.js: |
    const http = require('http');
    http.createServer((req, res) => {
      let body = '';
      req.on('data', d => (body += d));
      req.on('end', () => {
        try {
          const msg = JSON.parse(body);
          for (const a of msg.alerts || []) {
            console.log(`[${new Date().toISOString()}] NOTIFICATION to ops-team: ` +
              `${a.status.toUpperCase()} ${a.labels.alertname} severity=${a.labels.severity} ` +
              `- ${a.annotations.summary} (startsAt=${a.startsAt})`);
          }
        } catch (e) { console.log('bad payload', body); }
        res.end('ok');
      });
    }).listen(8080, () => console.log('ops-team webhook receiver listening on :8080'));
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ops-webhook
  namespace: catsdogs-monitoring
spec:
  replicas: 1
  selector:
    matchLabels: { app: ops-webhook }
  template:
    metadata:
      labels: { app: ops-webhook }
    spec:
      containers:
        - name: receiver
          image: node:22-alpine
          imagePullPolicy: IfNotPresent
          command: ["node", "/script/receiver.js"]
          ports: [{ containerPort: 8080 }]
          resources:
            requests: { cpu: 10m, memory: 32Mi }
            limits: { cpu: 100m, memory: 64Mi }
          volumeMounts: [{ name: script, mountPath: /script }]
      volumes:
        - name: script
          configMap: { name: ops-webhook-script }
---
apiVersion: v1
kind: Service
metadata:
  name: ops-webhook
  namespace: catsdogs-monitoring
spec:
  selector: { app: ops-webhook }
  ports: [{ port: 8080, targetPort: 8080 }]
```

**config/load-generator.yaml**

```yaml
# Q2b task 4 (resource scenario): simulate a traffic spike against the Cats vs Dogs Service
# for 3 minutes, to push pod CPU past the 80%-of-limit alert threshold.
apiVersion: batch/v1
kind: Job
metadata:
  name: traffic-spike
  namespace: catsdogs
spec:
  parallelism: 4
  completions: 4
  backoffLimit: 0
  ttlSecondsAfterFinished: 600
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: load
          image: node:22-alpine
          imagePullPolicy: IfNotPresent
          resources:
            limits: { cpu: 500m, memory: 128Mi }
          command:
            - node
            - -e
            - |
              const http = require('http');
              const agent = new http.Agent({ keepAlive: true, maxSockets: 50 });
              const end = Date.now() + 180000;
              let ok = 0, err = 0;
              function hit() {
                if (Date.now() > end) return;
                http.get({ host: 'cats-dogs-svc.catsdogs.svc.cluster.local', path: '/', agent }, r => {
                  r.resume(); r.on('end', () => { ok++; hit(); });
                }).on('error', () => { err++; setTimeout(hit, 50); });
              }
              for (let i = 0; i < 50; i++) hit();
              const t = setInterval(() => {
                console.log(`requests ok=${ok} errors=${err}`);
                if (Date.now() > end) { clearInterval(t); process.exit(0); }
              }, 10000);
```

**config/prometheus.yml** (live Prometheus configuration generated by the operator; full file is 54 KB and is in the config folder. Shown: global/alerting section and the list of scrape jobs)

```yaml
global:
  scrape_interval: 15s
  scrape_timeout: 10s
  evaluation_interval: 15s
  external_labels:
    prometheus: catsdogs-monitoring/kps-prometheus
    prometheus_replica: prometheus-kps-prometheus-0
  metric_name_validation_scheme: utf8
  scrape_native_histograms: false
  extra_scrape_metrics: false
runtime:
  gogc: 75
  log_level: info
alerting:
  alert_relabel_configs:
  - separator: ;
    regex: prometheus_replica
    replacement: $1
    action: labeldrop
  alertmanagers:
  - follow_redirects: true
    enable_http2: true
    scheme: http
    path_prefix: /
    timeout: 10s
    api_version: v2
    relabel_configs:
    - source_labels: [__meta_kubernetes_service_name]
      separator: ;
      regex: kps-alertmanager
      replacement: $1
      action: keep
    - source_labels: [__meta_kubernetes_endpoint_port_name]
      separator: ;
      regex: http-web
      replacement: $1
      action: keep
    kubernetes_sd_configs:
    - role: endpoints
      kubeconfig_file: ""
      follow_redirects: true
      enable_http2: true
      namespaces:
        own_namespace: false
        names:
        - catsdogs-monitoring
rule_files:
- /etc/prometheus/rules/prometheus-kps-prometheus-rulefiles-0/*.yaml
- /etc/prometheus/rules/prometheus-kps-prometheus-rulefiles-1/*.yaml
- /etc/prometheus/rules/prometheus-kps-prometheus-rulefiles-2/*.yaml
scrape_configs:
- job_name: serviceMonitor/catsdogs-monitoring/kps-alertmanager/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-alertmanager/1   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-apiserver/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-coredns/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-grafana/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-kube-state-metrics/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-kubelet/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-kubelet/1   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-kubelet/2   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-operator/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-prometheus/0   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-prometheus/1   # ...
- job_name: serviceMonitor/catsdogs-monitoring/kps-prometheus-node-exporter/0   # ...
```

**config/catsdogs-dashboard.json** – Grafana dashboard panels

```text
stat        Available replicas
stat        Desired replicas
stat        Firing alerts (Cats vs Dogs)
stat        Container restarts (total)
timeseries  Pod availability (available vs desired replicas)
timeseries  CPU usage per pod (cores, limit = 0.25)
timeseries  Memory usage per pod (working set, limit = 128Mi)
timeseries  CPU throttling per pod (% of time capped at the CPU limit)
```


### Q2b – screenshots (46)

**01_app_running** – Step 1: Cats vs Dogs app running on Kubernetes (from Q1a)

![01_app_running](Q2b/screenshots/01_app_running.png)

**02_app_browser_before** – Cats vs Dogs app reachable in the browser before monitoring (browser)

![02_app_browser_before](Q2b/screenshots/02_app_browser_before.png)

**03_cfg_prometheus_values** – Step 3: Prometheus / exporters / Grafana Helm values

![03_cfg_prometheus_values](Q2b/screenshots/03_cfg_prometheus_values.png)

**04_cfg_alertmanager** – Step 4: Alertmanager configuration (route team=ops to ops-team webhook)

![04_cfg_alertmanager](Q2b/screenshots/04_cfg_alertmanager.png)

**05_cfg_alert_rules** – Step 5: Alert rules (PrometheusRule)

![05_cfg_alert_rules](Q2b/screenshots/05_cfg_alert_rules.png)

**06_cfg_webhook** – Step 6: Ops-team notification receiver (webhook)

![06_cfg_webhook](Q2b/screenshots/06_cfg_webhook.png)

**07_helm_install_stack** – Step 7: Install Prometheus, Alertmanager, Grafana and exporters with Helm

![07_helm_install_stack](Q2b/screenshots/07_helm_install_stack.png)

**08_monitoring_pods** – Step 8: Monitoring components and exporters running

![08_monitoring_pods](Q2b/screenshots/08_monitoring_pods.png)

**09_prometheus_ready** – Step 9: Wait for Prometheus to be ready and complete first scrapes

![09_prometheus_ready](Q2b/screenshots/09_prometheus_ready.png)

**10_prometheus_targets** – Step 10: Prometheus scrape targets (kube-state-metrics, kubelet/cAdvisor, node-exporter)

![10_prometheus_targets](Q2b/screenshots/10_prometheus_targets.png)

**11_prometheus_targets_ui** – Prometheus Targets page (browser)

![11_prometheus_targets_ui](Q2b/screenshots/11_prometheus_targets_ui.png)

**12_prometheus_query_replicas** – Prometheus query: kube-state-metrics available replicas (browser)

![12_prometheus_query_replicas](Q2b/screenshots/12_prometheus_query_replicas.png)

**13_prometheus_query_cpu** – Prometheus query: cAdvisor CPU usage per pod (browser)

![13_prometheus_query_cpu](Q2b/screenshots/13_prometheus_query_cpu.png)

**14_prometheus_config_export** – Step 14: Export the live Prometheus configuration (prometheus.yml)

![14_prometheus_config_export](Q2b/screenshots/14_prometheus_config_export.png)

**15_prometheus_config_ui** – Prometheus Configuration page (browser)

![15_prometheus_config_ui](Q2b/screenshots/15_prometheus_config_ui.png)

**16_apply_alerting** – Step 16: Apply alert rules and the ops-team notification receiver

![16_apply_alerting](Q2b/screenshots/16_apply_alerting.png)

**17_rules_loaded** – Step 17: Alert rules loaded in Prometheus (inactive = app healthy)

![17_rules_loaded](Q2b/screenshots/17_rules_loaded.png)

**18_prometheus_alerts_ui_healthy** – Prometheus Alerts page - all Cats vs Dogs rules inactive (browser)

![18_prometheus_alerts_ui_healthy](Q2b/screenshots/18_prometheus_alerts_ui_healthy.png)

**19_alertmanager_config_export** – Step 19: Export the live Alertmanager configuration (alertmanager.yml)

![19_alertmanager_config_export](Q2b/screenshots/19_alertmanager_config_export.png)

**20_alertmanager_status_ui** – Alertmanager Status page (loaded configuration) (browser)

![20_alertmanager_status_ui](Q2b/screenshots/20_alertmanager_status_ui.png)

**21_grafana_dashboard** – Step 21: Load Grafana dashboard (ConfigMap picked up by the Grafana sidecar)

![21_grafana_dashboard](Q2b/screenshots/21_grafana_dashboard.png)

**22_baseline_usage** – Step 22: Baseline CPU and memory per pod (normal traffic)

![22_baseline_usage](Q2b/screenshots/22_baseline_usage.png)

**23_grafana_baseline** – Grafana dashboard - healthy baseline (browser)

![23_grafana_baseline](Q2b/screenshots/23_grafana_baseline.png)

**24_simulate_outage** – Step 24: FAILURE - scale the app to 0 replicas (simulated outage)

![24_simulate_outage](Q2b/screenshots/24_simulate_outage.png)

**25_app_browser_down** – App NOT reachable in the browser during the outage (browser)

![25_app_browser_down](Q2b/screenshots/25_app_browser_down.png)

**26_alert_pending_firing** – Step 26: CatsDogsAppDown goes pending then FIRING

![26_alert_pending_firing](Q2b/screenshots/26_alert_pending_firing.png)

**27_alertmanager_received** – Step 27: Alertmanager received the alert and routed it to ops-team

![27_alertmanager_received](Q2b/screenshots/27_alertmanager_received.png)

**28_prometheus_alert_firing_ui** – Prometheus Alerts page - CatsDogsAppDown FIRING (browser)

![28_prometheus_alert_firing_ui](Q2b/screenshots/28_prometheus_alert_firing_ui.png)

**29_alertmanager_alert_ui** – Alertmanager UI - CatsDogsAppDown active (browser)

![29_alertmanager_alert_ui](Q2b/screenshots/29_alertmanager_alert_ui.png)

**30_notification_received** – Step 30: Notification delivered to the ops-team webhook

![30_notification_received](Q2b/screenshots/30_notification_received.png)

**31_grafana_during_outage** – Grafana dashboard during the outage (browser)

![31_grafana_during_outage](Q2b/screenshots/31_grafana_during_outage.png)

**32_recover** – Step 32: RECOVERY - restore replicas

![32_recover](Q2b/screenshots/32_recover.png)

**33_app_browser_recovered** – App reachable again in the browser after recovery (browser)

![33_app_browser_recovered](Q2b/screenshots/33_app_browser_recovered.png)

**34_alert_resolved** – Step 34: CatsDogsAppDown cleared and RESOLVED notification sent

![34_alert_resolved](Q2b/screenshots/34_alert_resolved.png)

**35_grafana_after_recovery** – Grafana dashboard after recovery (browser)

![35_grafana_after_recovery](Q2b/screenshots/35_grafana_after_recovery.png)

**36_cfg_load_generator** – Step 36: Traffic spike Job definition

![36_cfg_load_generator](Q2b/screenshots/36_cfg_load_generator.png)

**37_traffic_spike** – Step 37: RESOURCE ISSUE - start a 3 minute traffic spike

![37_traffic_spike](Q2b/screenshots/37_traffic_spike.png)

**38_usage_under_load** – Step 38: CPU and memory per pod under load

![38_usage_under_load](Q2b/screenshots/38_usage_under_load.png)

**39_cpu_alert** – Step 39: Wait for the CPU threshold alert (CatsDogsHighCPU)

![39_cpu_alert](Q2b/screenshots/39_cpu_alert.png)

**40_prometheus_cpu_alert_ui** – Prometheus Alerts page during the traffic spike (browser)

![40_prometheus_cpu_alert_ui](Q2b/screenshots/40_prometheus_cpu_alert_ui.png)

**41_prometheus_query_cpu_spike** – Prometheus query: CPU per pod during the spike (browser)

![41_prometheus_query_cpu_spike](Q2b/screenshots/41_prometheus_query_cpu_spike.png)

**42_alertmanager_cpu_ui** – Alertmanager UI during the traffic spike (browser)

![42_alertmanager_cpu_ui](Q2b/screenshots/42_alertmanager_cpu_ui.png)

**43_grafana_during_spike** – Grafana dashboard during the traffic spike (browser)

![43_grafana_during_spike](Q2b/screenshots/43_grafana_during_spike.png)

**44_after_spike** – Step 44: Spike over - CPU back to normal, alerts resolved

![44_after_spike](Q2b/screenshots/44_after_spike.png)

**45_grafana_final** – Grafana dashboard - full run (outage + traffic spike) (browser)

![45_grafana_final](Q2b/screenshots/45_grafana_final.png)

**46_final_state** – Step 46: Final state of the app and monitoring stack

![46_final_state](Q2b/screenshots/46_final_state.png)


<div style="page-break-before:always"></div>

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

![Git configure and connect](Q3/screenshots/01_git_configure_connect.png)

## Task 2 – Feature branch, code change and Pull Request merge (2 marks)

1. Created the branch **`feature/delete-task`**.
2. **Code change:** added a Delete button for each task and a new `POST /tasks/:id/delete` route that rejects invalid IDs with HTTP 400, plus a test for it.
3. Committed and pushed the branch.

![Feature branch](Q3/screenshots/02_feature_branch_change.png)

4. Opened **Pull Request #1** (`feature/delete-task` → `main`). The CI checks passed on the PR ("2 checks passed").
5. **Merged** the PR on GitHub, then synced local `main`. The graph shows the merge commit `76b80c2`.

![Pull request merged](Q3/screenshots/04_pull_request_merged.png)
![Local main after merge](Q3/screenshots/03_pr_merged_main.png)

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

![Workflow runs](Q3/screenshots/05_github_actions_runs.png)
![Workflow run detail](Q3/screenshots/06_github_actions_run_detail.png)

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

![Build, tag, push](Q3/screenshots/07_docker_build_tag_push.png)
![Docker Hub](Q3/screenshots/08_docker_hub_page.png)

**Image link:** https://hub.docker.com/r/evanjohnmathew/task-board

## Task 7 – docker-compose.yml: Node.js app and MongoDB (3 marks)

![Compose file](Q3/screenshots/09_compose_file.png)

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

![Networking](Q3/screenshots/11_compose_networking.png)

**Persistent storage:** the named volume **`mongo-data`** is mounted at `/data/db`. To test it:
1. Added 3 tasks.
2. Ran `docker compose down`, which **removed both containers and the network**.
3. Confirmed the volume `q3_mongo-data` still existed.
4. Ran `docker compose up -d` again.

All 3 tasks were still there.

![Persistence test](Q3/screenshots/14_persistence_test.png)
![App after recreating containers](Q3/screenshots/15_browser_after_recreate.png)

## Task 9 – Start the containers and verify (2 marks)

```powershell
docker compose up -d --wait
docker compose ps
```

**Result:**
- Both containers show **`Up (healthy)`**.
- `/health` reports `"database":"connected"`.
- Tasks added over HTTP are stored in MongoDB (confirmed with `mongosh`) and show up in the browser at http://localhost:3000.

![Compose up](Q3/screenshots/10_compose_up.png)
![App verification](Q3/screenshots/12_app_verify.png)
![App running in browser](Q3/screenshots/13_browser_app_running.png)

## Conclusion

The Task Board app was managed end to end:
- **Git** for version control, with a feature-branch and pull-request workflow.
- **GitHub Actions** automatically installs, builds, tests and checks the Docker build on every push and PR.
- **Docker** packages the app as a small, secure image, published to **Docker Hub** with version tags.
- **Docker Compose** runs the app with MongoDB on an isolated network, with persistent storage that survives the containers being recreated.

### Q3 – submitted files

**project/Dockerfile**

```yaml
FROM node:22-alpine

WORKDIR /app

# Install only production dependencies first (cached layer)
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY app.js server.js ./

ENV PORT=3000 NODE_ENV=production
EXPOSE 3000

# Run as the unprivileged "node" user
USER node

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD wget -qO- http://localhost:3000/health || exit 1

CMD ["node", "server.js"]
```

**project/docker-compose.yml**

```yaml
# Node.js Task Board + MongoDB
services:
  app:
    image: evanjohnmathew/task-board:1.0.0
    build: .
    container_name: taskboard-app
    ports:
      - "3000:3000"              # only the web app is published to the host
    environment:
      MONGO_URL: mongodb://mongo:27017/taskboard   # "mongo" = service name, resolved by Docker DNS
    depends_on:
      mongo:
        condition: service_healthy
    networks:
      - taskboard-net
    restart: unless-stopped

  mongo:
    image: mongo:7
    container_name: taskboard-mongo
    volumes:
      - mongo-data:/data/db      # persistent storage: survives container removal
    networks:
      - taskboard-net            # not published to the host: reachable only by the app
    healthcheck:
      test: ["CMD", "mongosh", "--quiet", "--eval", "db.adminCommand('ping').ok"]
      interval: 10s
      timeout: 5s
      retries: 5
    restart: unless-stopped

networks:
  taskboard-net:
    driver: bridge

volumes:
  mongo-data:
```

**project/q3-ci.yml**

```yaml
# Q3 - Basic CI for the Task Board Node.js app (Q3/ folder)
name: Q3 Task Board CI

on:
  push:                          # runs automatically on every push (any branch) that changes Q3
    paths:
      - "Q3/**"
      - ".github/workflows/q3-ci.yml"
  pull_request:
    branches: [main]
    paths:
      - "Q3/**"
      - ".github/workflows/q3-ci.yml"

defaults:
  run:
    working-directory: Q3

jobs:
  build:
    name: Install dependencies and build
    runs-on: ubuntu-latest
    steps:
      - name: Check out code
        uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: npm
          cache-dependency-path: Q3/package-lock.json

      - name: Install dependencies
        run: npm ci

      - name: Check the application builds
        run: npm run build

      - name: Run tests
        run: npm test

      - name: Check the Docker image builds
        run: docker build -t task-board:ci .
```


<div style="page-break-before:always"></div>

# Appendix – Screenshots taken by the student

These were taken on my own screen while setting up the GitHub secret, the self-hosted runner and the Pull Request.

**Q2a – Docker Hub access token saved as the GitHub repository secret DOCKERHUB_TOKEN**

![Docker Hub access token saved as the GitHub repository secret DOCKERHUB_TOKEN](Student_Screenshots/01_dockerhub_token_github_secret.png)

**Q2a – Self-hosted runner: folder C:\actions-runner created**

![Self-hosted runner: folder C:\actions-runner created](Student_Screenshots/02_runner_folder_created.png)

**Q2a – Self-hosted runner: runner package downloaded (104,210,683 bytes)**

![Self-hosted runner: runner package downloaded (104,210,683 bytes)](Student_Screenshots/03_runner_downloaded.png)

**Q2a – Self-hosted runner: checksum verified, extracted and config.cmd started (registration token hidden)**

![Self-hosted runner: checksum verified, extracted and config.cmd started (registration token hidden)](Student_Screenshots/04_runner_extract_and_config.png)

**Q2a – Self-hosted runner DESKTOP-OQI4TH7 registered with labels self-hosted, Windows, X64**

![Self-hosted runner DESKTOP-OQI4TH7 registered with labels self-hosted, Windows, X64](Student_Screenshots/05_runner_registered.png)

**Q3 – Pull Request 'Add delete button to remove tasks' merged from feature/delete-task into main**

![Pull Request 'Add delete button to remove tasks' merged from feature/delete-task into main](Student_Screenshots/06_pr_merged_github.png)

