# Q2b screenshots (in run order)

| # | File | What it shows |
|---|---|---|
| 1 | 01_app_running.png | Cats vs Dogs app running on Kubernetes (from Q1a) (terminal) |
| 2 | 02_app_browser_before.png | Cats vs Dogs app reachable in the browser before monitoring (browser) |
| 3 | 03_cfg_prometheus_values.png | Prometheus / exporters / Grafana Helm values (terminal) |
| 4 | 04_cfg_alertmanager.png | Alertmanager configuration (route team=ops to ops-team webhook) (terminal) |
| 5 | 05_cfg_alert_rules.png | Alert rules (PrometheusRule) (terminal) |
| 6 | 06_cfg_webhook.png | Ops-team notification receiver (webhook) (terminal) |
| 7 | 07_helm_install_stack.png | Install Prometheus, Alertmanager, Grafana and exporters with Helm (terminal) |
| 8 | 08_monitoring_pods.png | Monitoring components and exporters running (terminal) |
| 9 | 09_prometheus_ready.png | Wait for Prometheus to be ready and complete first scrapes (terminal) |
| 10 | 10_prometheus_targets.png | Prometheus scrape targets (kube-state-metrics, kubelet/cAdvisor, node-exporter) (terminal) |
| 11 | 11_prometheus_targets_ui.png | Prometheus Targets page (browser) |
| 12 | 12_prometheus_query_replicas.png | Prometheus query: kube-state-metrics available replicas (browser) |
| 13 | 13_prometheus_query_cpu.png | Prometheus query: cAdvisor CPU usage per pod (browser) |
| 14 | 14_prometheus_config_export.png | Export the live Prometheus configuration (prometheus.yml) (terminal) |
| 15 | 15_prometheus_config_ui.png | Prometheus Configuration page (browser) |
| 16 | 16_apply_alerting.png | Apply alert rules and the ops-team notification receiver (terminal) |
| 17 | 17_rules_loaded.png | Alert rules loaded in Prometheus (inactive = app healthy) (terminal) |
| 18 | 18_prometheus_alerts_ui_healthy.png | Prometheus Alerts page - all Cats vs Dogs rules inactive (browser) |
| 19 | 19_alertmanager_config_export.png | Export the live Alertmanager configuration (alertmanager.yml) (terminal) |
| 20 | 20_alertmanager_status_ui.png | Alertmanager Status page (loaded configuration) (browser) |
| 21 | 21_grafana_dashboard.png | Load Grafana dashboard (ConfigMap picked up by the Grafana sidecar) (terminal) |
| 22 | 22_baseline_usage.png | Baseline CPU and memory per pod (normal traffic) (terminal) |
| 23 | 23_grafana_baseline.png | Grafana dashboard - healthy baseline (browser) |
| 24 | 24_simulate_outage.png | FAILURE - scale the app to 0 replicas (simulated outage) (terminal) |
| 25 | 25_app_browser_down.png | App NOT reachable in the browser during the outage (browser) |
| 26 | 26_alert_pending_firing.png | CatsDogsAppDown goes pending then FIRING (terminal) |
| 27 | 27_alertmanager_received.png | Alertmanager received the alert and routed it to ops-team (terminal) |
| 28 | 28_prometheus_alert_firing_ui.png | Prometheus Alerts page - CatsDogsAppDown FIRING (browser) |
| 29 | 29_alertmanager_alert_ui.png | Alertmanager UI - CatsDogsAppDown active (browser) |
| 30 | 30_notification_received.png | Notification delivered to the ops-team webhook (terminal) |
| 31 | 31_grafana_during_outage.png | Grafana dashboard during the outage (browser) |
| 32 | 32_recover.png | RECOVERY - restore replicas (terminal) |
| 33 | 33_app_browser_recovered.png | App reachable again in the browser after recovery (browser) |
| 34 | 34_alert_resolved.png | CatsDogsAppDown cleared and RESOLVED notification sent (terminal) |
| 35 | 35_grafana_after_recovery.png | Grafana dashboard after recovery (browser) |
| 36 | 36_cfg_load_generator.png | Traffic spike Job definition (terminal) |
| 37 | 37_traffic_spike.png | RESOURCE ISSUE - start a 3 minute traffic spike (terminal) |
| 38 | 38_usage_under_load.png | CPU and memory per pod under load (terminal) |
| 39 | 39_cpu_alert.png | Wait for the CPU threshold alert (CatsDogsHighCPU) (terminal) |
| 40 | 40_prometheus_cpu_alert_ui.png | Prometheus Alerts page during the traffic spike (browser) |
| 41 | 41_prometheus_query_cpu_spike.png | Prometheus query: CPU per pod during the spike (browser) |
| 42 | 42_alertmanager_cpu_ui.png | Alertmanager UI during the traffic spike (browser) |
| 43 | 43_grafana_during_spike.png | Grafana dashboard during the traffic spike (browser) |
| 44 | 44_after_spike.png | Spike over - CPU back to normal, alerts resolved (terminal) |
| 45 | 45_grafana_final.png | Grafana dashboard - full run (outage + traffic spike) (browser) |
| 46 | 46_final_state.png | Final state of the app and monitoring stack (terminal) |
