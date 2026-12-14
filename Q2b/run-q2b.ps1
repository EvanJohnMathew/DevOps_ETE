# Q2b end-to-end run: install monitoring, configure alerts + dashboard, simulate failures,
# and capture EVERY action (.txt + terminal .png, plus real browser screenshots) into Submission\Q2b.
# Screenshots are numbered in run order; screenshots\INDEX.md lists them with titles.
# Prerequisite: Q1a done -> deployment cats-dogs running in namespace catsdogs.
# Usage:  powershell -ExecutionPolicy Bypass -File "Q2b\run-q2b.ps1"
$ErrorActionPreference = 'Stop'
$root   = Split-Path $PSScriptRoot -Parent
$sub    = Join-Path $root 'Submission\Q2b'
$shots  = Join-Path $sub 'screenshots'
$cfgOut = Join-Path $sub 'config'
$index  = Join-Path $shots 'INDEX.md'
$step   = Join-Path $root 'tools\step.py'
$promq  = Join-Path $root 'tools\promq.py'
$chrome = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
$ns     = 'catsdogs-monitoring'
$pq     = "python '$promq'"   # quoted: the folder path contains spaces
Remove-Item $shots -Recurse -Force -ErrorAction SilentlyContinue   # fresh evidence on every run
New-Item -ItemType Directory -Force $shots, $cfgOut | Out-Null
Set-Location (Join-Path $PSScriptRoot 'monitoring')

# helm installed by winget may not be on this shell's PATH yet
if (-not (Get-Command helm -ErrorAction SilentlyContinue)) {
    $env:Path += ";$env:LOCALAPPDATA\Microsoft\WinGet\Links;$env:LOCALAPPDATA\Microsoft\WinGet\Packages\Helm.Helm_Microsoft.Winget.Source_8wekyb3d8bbwe\windows-amd64"
    if (-not (Get-Command helm -ErrorAction SilentlyContinue)) { throw 'helm not found: winget install Helm.Helm' }
}
kubectl get deployment cats-dogs -n catsdogs | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Q1a app not deployed (deployment cats-dogs in namespace catsdogs). Run Q1a first.' }

$script:n = 0
"# Q2b screenshots (in run order)`n`n| # | File | What it shows |`n|---|---|---|" | Set-Content $index -Encoding utf8
function Next($slug, $title, $kind) {
    $script:n++
    $name = '{0:D2}_{1}' -f $script:n, $slug
    "| $script:n | $name.png | $title ($kind) |" | Add-Content $index -Encoding utf8
    $name
}
# Terminal step: runs each command, saves NN_slug.txt and NN_slug.png
function Step($slug, $title) {
    $name = Next $slug $title 'terminal'
    python $step $shots $name "Step $($script:n): $title" @args
    if ($LASTEXITCODE) { throw "step $name failed" }
}
# Browser step: real headless-Chrome screenshot of a page
function Shot($slug, $title, $url, $height = 1000) {
    $name = Next $slug $title 'browser'
    $png = Join-Path $shots "$name.png"
    Start-Process $chrome -Wait -ArgumentList @('--headless=new', '--disable-gpu', '--hide-scrollbars',
        "--user-data-dir=$env:TEMP\q2b-chrome", "--window-size=1600,$height", '--virtual-time-budget=20000',
        "--screenshot=`"$png`"", "`"$url`"")   # quoted: path has spaces, URL has &
    Write-Host "screenshot $png <- $url"
}
function PromGraph($expr) { 'http://localhost:30090/query?g0.expr=' + [uri]::EscapeDataString($expr) + '&g0.tab=graph&g0.range_input=30m' }

$app     = 'http://localhost:30080'
$grafana = 'http://localhost:30300/d/catsdogs-overview/cats-vs-dogs-application-monitoring?orgId=1&from=now-30m&to=now'
$cpuExpr = 'sum by (pod) (rate(container_cpu_usage_seconds_total{namespace="catsdogs",pod=~"cats-dogs-[a-z0-9]+-[a-z0-9]+"}[1m]))'
$origReplicas = kubectl get deployment cats-dogs -n catsdogs -o jsonpath='{.spec.replicas}'

# ---------- Starting point ----------
Step 'app_running' 'Cats vs Dogs app running on Kubernetes (from Q1a)' `
    'kubectl get deployment,pods,svc -n catsdogs -o wide' `
    "(Invoke-WebRequest $app/health -UseBasicParsing).Content"
Shot 'app_browser_before' 'Cats vs Dogs app reachable in the browser before monitoring' $app

# ---------- Configuration files ----------
Step 'cfg_prometheus_values' 'Prometheus / exporters / Grafana Helm values' 'Get-Content kube-prometheus-values.yaml'
Step 'cfg_alertmanager' 'Alertmanager configuration (route team=ops to ops-team webhook)' 'Get-Content alertmanager-config.yaml'
Step 'cfg_alert_rules' 'Alert rules (PrometheusRule)' 'Get-Content catsdogs-alert-rules.yaml'
Step 'cfg_webhook' 'Ops-team notification receiver (webhook)' 'Get-Content ops-webhook.yaml'

# ---------- Task 1: Prometheus + exporters ----------
Step 'helm_install_stack' 'Install Prometheus, Alertmanager, Grafana and exporters with Helm' `
    'helm version --short' `
    "helm upgrade --install kps oci://ghcr.io/prometheus-community/charts/kube-prometheus-stack -n $ns --create-namespace -f kube-prometheus-values.yaml -f alertmanager-config.yaml --wait --timeout 15m" `
    "helm list -n $ns"
# chart pulled from the official OCI registry on ghcr.io (prometheus-community.github.io is blocked on this network)
helm status kps -n $ns | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Helm install of kube-prometheus-stack failed - see 07_helm_install_stack.txt' }
Step 'monitoring_pods' 'Monitoring components and exporters running' `
    "kubectl get pods,svc -n $ns" `
    "kubectl get prometheus,alertmanager,servicemonitors -n $ns"
Step 'prometheus_ready' 'Wait for Prometheus to be ready and complete first scrapes' `
    "$pq wait-url http://localhost:30090/-/ready 300" `
    'Start-Sleep 30; Get-Date -Format HH:mm:ss'
python $promq wait-url 'http://localhost:30090/-/ready' 5 | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Prometheus not reachable on http://localhost:30090' }
Step 'prometheus_targets' 'Prometheus scrape targets (kube-state-metrics, kubelet/cAdvisor, node-exporter)' "$pq targets"
Shot 'prometheus_targets_ui' 'Prometheus Targets page' 'http://localhost:30090/targets' 1600
Shot 'prometheus_query_replicas' 'Prometheus query: kube-state-metrics available replicas' `
    (PromGraph 'kube_deployment_status_replicas_available{namespace="catsdogs"}')
Shot 'prometheus_query_cpu' 'Prometheus query: cAdvisor CPU usage per pod' (PromGraph $cpuExpr)
Step 'prometheus_config_export' 'Export the live Prometheus configuration (prometheus.yml)' `
    "$pq prom-config '$cfgOut\prometheus.yml'" `
    "Get-Content '$cfgOut\prometheus.yml' -TotalCount 60"
Shot 'prometheus_config_ui' 'Prometheus Configuration page' 'http://localhost:30090/config'

# ---------- Task 2: alert rules + Alertmanager ----------
Step 'apply_alerting' 'Apply alert rules and the ops-team notification receiver' `
    'kubectl apply -f catsdogs-alert-rules.yaml' `
    'kubectl apply -f ops-webhook.yaml' `
    "kubectl rollout status deployment/ops-webhook -n $ns --timeout=120s" `
    "kubectl get prometheusrules -n $ns catsdogs-alerts" `
    'Start-Sleep 45; Get-Date -Format HH:mm:ss'
Step 'rules_loaded' 'Alert rules loaded in Prometheus (inactive = app healthy)' "$pq rules" "$pq alerts"
Shot 'prometheus_alerts_ui_healthy' 'Prometheus Alerts page - all Cats vs Dogs rules inactive' 'http://localhost:30090/alerts' 1400
Step 'alertmanager_config_export' 'Export the live Alertmanager configuration (alertmanager.yml)' `
    "$pq am-config '$cfgOut\alertmanager.yml'" `
    "Get-Content '$cfgOut\alertmanager.yml'"
Shot 'alertmanager_status_ui' 'Alertmanager Status page (loaded configuration)' 'http://localhost:30093/#/status' 1400

# ---------- Task 3: Grafana dashboard ----------
Step 'grafana_dashboard' 'Load Grafana dashboard (ConfigMap picked up by the Grafana sidecar)' `
    "kubectl create configmap catsdogs-dashboard -n $ns --from-file=catsdogs-dashboard.json --dry-run=client -o yaml | kubectl apply -f -" `
    "kubectl label configmap catsdogs-dashboard -n $ns grafana_dashboard=1 --overwrite" `
    "$pq wait-url http://localhost:30300/api/dashboards/uid/catsdogs-overview 180" `
    'Start-Sleep 60; Get-Date -Format HH:mm:ss'
Step 'baseline_usage' 'Baseline CPU and memory per pod (normal traffic)' "$pq usage"
Shot 'grafana_baseline' 'Grafana dashboard - healthy baseline' $grafana 1200

# ---------- Task 4a: simulate application failure ----------
Step 'simulate_outage' 'FAILURE - scale the app to 0 replicas (simulated outage)' `
    'Get-Date -Format HH:mm:ss' `
    'kubectl scale deployment cats-dogs -n catsdogs --replicas=0' `
    'Start-Sleep 10; kubectl get deployment,pods -n catsdogs' `
    "try { (Invoke-WebRequest $app/health -UseBasicParsing -TimeoutSec 5).StatusCode } catch { 'App unreachable: ' + `$_.Exception.Message }"
# headless Chrome cannot screenshot its own error pages, so the browser request goes through probe.html
Shot 'app_browser_down' 'App NOT reachable in the browser during the outage' `
    ('file:///' + ((Join-Path $root 'tools\probe.html') -replace '\\', '/' -replace ' ', '%20') + '?url=' + [uri]::EscapeDataString($app))
Step 'alert_pending_firing' 'CatsDogsAppDown goes pending then FIRING' `
    "$pq alerts" `
    "$pq wait-alert CatsDogsAppDown firing 300" `
    "$pq alerts"
Step 'alertmanager_received' 'Alertmanager received the alert and routed it to ops-team' `
    "Start-Sleep 20; $pq am-alerts"
Shot 'prometheus_alert_firing_ui' 'Prometheus Alerts page - CatsDogsAppDown FIRING' 'http://localhost:30090/alerts' 1400
Shot 'alertmanager_alert_ui' 'Alertmanager UI - CatsDogsAppDown active' 'http://localhost:30093/#/alerts'
Step 'notification_received' 'Notification delivered to the ops-team webhook' "kubectl logs deployment/ops-webhook -n $ns"
Shot 'grafana_during_outage' 'Grafana dashboard during the outage' $grafana 1200

Step 'recover' 'RECOVERY - restore replicas' `
    'Get-Date -Format HH:mm:ss' `
    "kubectl scale deployment cats-dogs -n catsdogs --replicas=$origReplicas" `
    'kubectl rollout status deployment/cats-dogs -n catsdogs --timeout=180s' `
    'kubectl get deployment,pods -n catsdogs' `
    "(Invoke-WebRequest $app/health -UseBasicParsing).Content"
Shot 'app_browser_recovered' 'App reachable again in the browser after recovery' $app
Step 'alert_resolved' 'CatsDogsAppDown cleared and RESOLVED notification sent' `
    "$pq wait-alert CatsDogsAppDown cleared 300" `
    "Start-Sleep 45; $pq am-alerts" `
    "kubectl logs deployment/ops-webhook -n $ns"
Shot 'grafana_after_recovery' 'Grafana dashboard after recovery' $grafana 1200

# ---------- Task 4b: simulate resource issue (traffic spike) ----------
Step 'cfg_load_generator' 'Traffic spike Job definition' 'Get-Content load-generator.yaml'
Step 'traffic_spike' 'RESOURCE ISSUE - start a 3 minute traffic spike' `
    'Get-Date -Format HH:mm:ss' `
    'kubectl delete job traffic-spike -n catsdogs --ignore-not-found' `
    'kubectl apply -f load-generator.yaml' `
    'Start-Sleep 20; kubectl get jobs,pods -n catsdogs'
Step 'usage_under_load' 'CPU and memory per pod under load' `
    "Start-Sleep 60; $pq usage" `
    "$pq alerts"
Step 'cpu_alert' 'Wait for the CPU threshold alert (CatsDogsHighCPU)' `
    "$pq wait-alert CatsDogsHighCPU firing 150" `
    "$pq usage" `
    "$pq alerts" `
    "Start-Sleep 20; $pq am-alerts" `
    "kubectl logs deployment/ops-webhook -n $ns --tail=10"
Shot 'prometheus_cpu_alert_ui' 'Prometheus Alerts page during the traffic spike' 'http://localhost:30090/alerts' 1400
Shot 'prometheus_query_cpu_spike' 'Prometheus query: CPU per pod during the spike' (PromGraph $cpuExpr)
Shot 'alertmanager_cpu_ui' 'Alertmanager UI during the traffic spike' 'http://localhost:30093/#/alerts'
Shot 'grafana_during_spike' 'Grafana dashboard during the traffic spike' $grafana 1200

Step 'after_spike' 'Spike over - CPU back to normal, alerts resolved' `
    'kubectl wait --for=condition=complete job/traffic-spike -n catsdogs --timeout=300s' `
    'kubectl logs job/traffic-spike -n catsdogs --tail=3' `
    "$pq wait-alert CatsDogsHighCPU cleared 300" `
    "Start-Sleep 45; $pq usage" `
    "$pq alerts" `
    "kubectl logs deployment/ops-webhook -n $ns"
Shot 'grafana_final' 'Grafana dashboard - full run (outage + traffic spike)' $grafana 1200

Step 'final_state' 'Final state of the app and monitoring stack' `
    'kubectl get deployment,pods,svc -n catsdogs' `
    "kubectl get pods,svc -n $ns" `
    "helm list -n $ns"

# ---------- collect config files ----------
Copy-Item kube-prometheus-values.yaml, alertmanager-config.yaml, catsdogs-alert-rules.yaml, ops-webhook.yaml,
          catsdogs-dashboard.json, load-generator.yaml $cfgOut -Force
$cpuFired = [bool](Select-String -Path (Join-Path $shots '*_cpu_alert.txt') -Pattern 'CatsDogsHighCPU is firing' -Quiet)
"cpu_alert_fired=$cpuFired`nscreenshots=$script:n`nrun_finished=$(Get-Date -Format s)" | Set-Content (Join-Path $sub 'run-summary.txt')
Write-Host "`nQ2b done: $script:n screenshots in $shots (CPU alert fired: $cpuFired)"
