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

![App tests](screenshots/01_app_test.png)

```powershell
docker build -t cats-dogs:v1 --build-arg APP_VERSION=v1 app
docker build -t cats-dogs:v2 --build-arg APP_VERSION=v2 app
```

![Build images](screenshots/02_build_images.png)

## Task 1 – Deployment with two replicas

[yaml/deployment.yaml](yaml/deployment.yaml) creates Deployment `cats-dogs` with `replicas: 2`, using image `cats-dogs:v1`. Readiness and liveness probes on `/health` ensure traffic only goes to healthy pods.

```powershell
kubectl apply -f k8s\namespace.yaml
kubectl apply -f k8s\deployment.yaml
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl get deployments -n catsdogs
kubectl get pods -n catsdogs -o wide
```

![Create deployment](screenshots/03_create_deployment.png)

**Result:** `cats-dogs 2/2` is ready, and two pods are `Running`.

## Task 2 – Service to expose the application

[yaml/service.yaml](yaml/service.yaml) creates a **NodePort** Service. It maps port 80 to container port 3000, and the app is published on node port **30080**. The Service selects pods with the label `app: cats-dogs` and load-balances across them.

```powershell
kubectl apply -f k8s\service.yaml
kubectl get svc -n catsdogs
kubectl get endpoints cats-dogs-svc -n catsdogs
curl.exe http://localhost:30080/health
```

![Create service](screenshots/04_create_service.png)

![Browser – v1 accessible](screenshots/06_browser_v1.png)

## Task 3 – CPU and memory requests and limits

Each container has the following settings:

| | CPU | Memory |
|---|---|---|
| requests (guaranteed for scheduling) | 100m | 64Mi |
| limits (hard cap) | 250m | 128Mi |

Requests let the scheduler place pods correctly. Limits stop one pod from starving the others during traffic spikes.

![Resources](screenshots/05_resources.png)

## Task 4 – Scale from two to four replicas

```powershell
kubectl scale deployment cats-dogs --replicas=4 -n catsdogs
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl get deployments -n catsdogs
kubectl get pods -n catsdogs -o wide
```

![Scale to 4](screenshots/07_scale_to_4.png)

**Result:** READY changed from `2/2` to `4/4`. Two new pods were created, and the Service picked them up automatically.

## Task 5 – Rolling update to a new image version

The Deployment uses `strategy: RollingUpdate` with `maxSurge: 1` and `maxUnavailable: 0`. Kubernetes creates one new v2 pod and waits until it is ready, then removes one old v1 pod, and repeats until all pods run v2. Full capacity is kept throughout, so there is no downtime.

```powershell
kubectl set image deployment/cats-dogs cats-dogs=cats-dogs:v2 -n catsdogs
kubectl annotate deployment cats-dogs -n catsdogs kubernetes.io/change-cause="Rolling update to cats-dogs:v2"
kubectl rollout status deployment/cats-dogs -n catsdogs
kubectl rollout history deployment/cats-dogs -n catsdogs
```

![Rolling update](screenshots/08_rolling_update.png)

**Result:** the rollout status shows the pods being replaced one by one (`1 out of 4 … 3 out of 4 … successfully rolled out`), and the history shows revision 1 (v1) and revision 2 (v2). If needed, `kubectl rollout undo deployment/cats-dogs -n catsdogs` would roll back to v1.

## Task 6 – Verify status and accessibility after the update

```powershell
kubectl get deployments -n catsdogs -o wide
kubectl get pods -n catsdogs -o wide
kubectl get rs -n catsdogs
curl.exe http://localhost:30080/health   # repeated 4x
```

![Verify after update](screenshots/09_verify_after_update.png)

![Browser – v2 accessible after update](screenshots/10_browser_v2.png)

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
