"""Small Prometheus / Alertmanager / Grafana API helper for the Q2b evidence steps.

usage:
  python promq.py targets                 # scrape targets and health
  python promq.py rules                   # Cats vs Dogs alert rules and state
  python promq.py alerts                  # Cats vs Dogs alerts in Prometheus
  python promq.py am-alerts               # alerts held by Alertmanager (and receiver)
  python promq.py usage                   # CPU / memory per Cats vs Dogs pod
  python promq.py prom-config <file>      # save live prometheus.yml
  python promq.py am-config <file>        # save live alertmanager.yml
  python promq.py wait-alert <name> <firing|cleared> [timeout_s]
  python promq.py wait-url <url> [timeout_s]
"""
import json
import sys
import time
import urllib.parse
import urllib.request

PROM, AM = "http://localhost:30090", "http://localhost:30093"


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def catsdogs_alerts():
    return [a for a in get(PROM + "/api/v1/alerts")["data"]["alerts"]
            if a["labels"]["alertname"].startswith("CatsDogs")]


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "targets":
        rows = {}
        for t in get(PROM + "/api/v1/targets")["data"]["activeTargets"]:
            k = t["labels"].get("job", "?")
            up, total = rows.get(k, (0, 0))
            rows[k] = (up + (t["health"] == "up"), total + 1)
        print(f"{'JOB (exporter)':45} {'UP/TOTAL':>9}")
        for k, (up, total) in sorted(rows.items()):
            print(f"{k:45} {f'{up}/{total}':>9}")
    elif cmd == "rules":
        for g in get(PROM + "/api/v1/rules")["data"]["groups"]:
            if g["name"].startswith("catsdogs"):
                for r in g["rules"]:
                    print(f"{g['name']:24} {r['name']:28} state={r.get('state','-'):9} health={r['health']}")
                    print(f"{'':24} expr: {' '.join(r['query'].split())}")
    elif cmd == "alerts":
        alerts = catsdogs_alerts()
        if not alerts:
            print("No Cats vs Dogs alerts pending or firing.")
        for a in alerts:
            print(f"{a['labels']['alertname']:28} state={a['state']:8} severity={a['labels'].get('severity')}"
                  f" activeAt={a['activeAt']} value={a['value']}")
    elif cmd == "am-alerts":
        alerts = [a for a in get(AM + "/api/v2/alerts") if a["labels"]["alertname"].startswith("CatsDogs")]
        if not alerts:
            print("Alertmanager holds no Cats vs Dogs alerts.")
        for a in alerts:
            print(f"{a['labels']['alertname']:28} status={a['status']['state']:10}"
                  f" receivers={[r['name'] for r in a['receivers']]} startsAt={a['startsAt']}")
    elif cmd == "usage":
        def q(expr):
            r = get(PROM + "/api/v1/query?" + urllib.parse.urlencode({"query": expr}))["data"]["result"]
            return {x["metric"].get("pod", "?"): float(x["value"][1]) for x in r}
        sel = 'namespace="catsdogs",pod=~"cats-dogs-[a-z0-9]+-[a-z0-9]+"'  # pod-level cAdvisor series on Docker Desktop
        cpu = q(f"sum by (pod) (rate(container_cpu_usage_seconds_total{{{sel}}}[1m]))")
        mem = q(f"sum by (pod) (container_memory_working_set_bytes{{{sel}}})")
        print(f"{'POD':40} {'CPU(m)':>8} {'% of 250m':>10} {'MEM(Mi)':>9} {'% of 128Mi':>11}")
        for pod in sorted(set(cpu) | set(mem)):
            c, m = cpu.get(pod, 0) * 1000, mem.get(pod, 0) / 2**20
            print(f"{pod:40} {c:8.0f} {c / 250:10.0%} {m:9.1f} {m / 128:11.0%}")
        if not cpu and not mem:
            print("No running Cats vs Dogs pods reporting metrics.")
    elif cmd == "prom-config":
        open(args[0], "w", encoding="utf-8").write(get(PROM + "/api/v1/status/config")["data"]["yaml"])
        print("saved", args[0])
    elif cmd == "am-config":
        open(args[0], "w", encoding="utf-8").write(get(AM + "/api/v2/status")["config"]["original"])
        print("saved", args[0])
    elif cmd == "wait-alert":
        name, want = args[0], args[1]
        deadline = time.time() + int(args[2] if len(args) > 2 else 300)
        while time.time() < deadline:
            states = [a["state"] for a in catsdogs_alerts() if a["labels"]["alertname"] == name]
            if (want == "firing" and "firing" in states) or (want == "cleared" and not states):
                print(f"{name} is {want} ({time.strftime('%H:%M:%S')})")
                return
            time.sleep(5)
        print(f"TIMEOUT: {name} did not become {want}")
        sys.exit(1)
    elif cmd == "wait-url":
        deadline = time.time() + int(args[1] if len(args) > 1 else 300)
        while time.time() < deadline:
            try:
                urllib.request.urlopen(args[0], timeout=5)
                print("reachable:", args[0])
                return
            except Exception:
                time.sleep(5)
        print("TIMEOUT waiting for", args[0])
        sys.exit(1)


if __name__ == "__main__":
    main()
