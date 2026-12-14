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

