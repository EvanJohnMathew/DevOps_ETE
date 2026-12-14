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

![ConfigMap and Secret](screenshots/01_configmap_secret.png)

The same `cats-dogs:v2` image is redeployed with [deployment-with-config.yaml](yaml/deployment-with-config.yaml), which:
- loads the whole ConfigMap as environment variables (`envFrom.configMapRef`);
- exposes the Secret keys as environment variables (`secretKeyRef`);
- mounts the Secret as a **read-only** volume at `/etc/secrets` (file mode `0400`).

```powershell
kubectl apply -f k8s\deployment-with-config.yaml
kubectl exec deploy/cats-dogs -n catsdogs -- printenv APP_TITLE THEME_COLOR LOG_LEVEL DB_USERNAME
kubectl exec deploy/cats-dogs -n catsdogs -- ls -l /etc/secrets/
```

![Inject config and secret](screenshots/02_inject_config_secret.png)

**Result:** the page title and theme colour now come from the ConfigMap, and the footer confirms "DB credentials loaded from Secret: **yes**". The application never displays the password.

![Browser – config applied](screenshots/03_browser_with_config.png)

## Task 1 – Job (one-time background task)

[job.yaml](yaml/job.yaml) runs a one-time **warm-up and health-verification task**. A `busybox` container calls the app's Service 5 times and reports the result. The Job is set with `restartPolicy: Never` and `backoffLimit: 3`, and `ttlSecondsAfterFinished` cleans it up automatically.

```powershell
kubectl apply -f k8s\job.yaml
kubectl wait --for=condition=complete job/cats-dogs-warmup-job -n catsdogs
kubectl get jobs -n catsdogs
kubectl logs job/cats-dogs-warmup-job -n catsdogs
```

![Job](screenshots/04_job.png)

**Result:** the Job shows `Complete 1/1`. The logs show 5 healthy responses served by different pods.

## Task 2 – CronJob (scheduled maintenance / data cleanup)

[cronjob.yaml](yaml/cronjob.yaml) runs a **stale-data cleanup task every 5 minutes** (`*/5 * * * *`). `concurrencyPolicy: Forbid` stops runs from overlapping, and history limits keep the job list tidy. A manual run was triggered from the CronJob template to show the task works straight away:

```powershell
kubectl apply -f k8s\cronjob.yaml
kubectl get cronjobs -n catsdogs
kubectl create job cleanup-manual-run --from=cronjob/cats-dogs-cleanup-cron -n catsdogs
kubectl logs job/cleanup-manual-run -n catsdogs
```

![CronJob](screenshots/05_cronjob.png)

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

![Helm lint](screenshots/06_helm_chart_lint.png)
![Helm install](screenshots/07_helm_install.png)
![Browser – Helm revision 1](screenshots/08_browser_helm_rev1.png)

**Upgrade after modifying configuration values.** [values-upgrade.yaml](helm-chart/values-upgrade.yaml) changes the title, theme colour (`#d35400`), log level (`debug`) and replica count (2 → 3):

```powershell
helm upgrade cats-dogs-release helm\cats-dogs -n catsdogs-helm -f helm\values-upgrade.yaml --wait
helm list -n catsdogs-helm
helm history cats-dogs-release -n catsdogs-helm
helm get values cats-dogs-release -n catsdogs-helm
```

![Helm upgrade](screenshots/09_helm_upgrade.png)
![Browser – Helm revision 2](screenshots/10_browser_helm_rev2.png)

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

![Final evidence](screenshots/11_final_jobs_cronjobs_helm.png)

## Conclusion

- **Jobs and CronJobs** move background and maintenance work out of the web pods, with retries and history handled by Kubernetes.
- **ConfigMaps and Secrets** separate configuration from the image, so one image runs in any environment.
- **Helm** packages everything as a versioned release that can be upgraded and rolled back.
