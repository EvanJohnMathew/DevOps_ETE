"""Build the combined, professionally formatted submission report (Word).

usage: python build_report.py <Submission dir> <out.docx>
Then run export_report.ps1 to refresh the table of contents and export the PDF with Word.
"""
import json
import pathlib
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor
from PIL import Image

SUB = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]).resolve()

NAVY, BLUE, GREY, DARK = "1F3864", "2E5597", "6B7280", "222222"
TEXT_W = Cm(17)          # A4 21 cm minus 2 x 2 cm margins
MAX_IMG_H = Cm(20.5)

QUESTIONS = [
    ("Q1a", "Question 1 (a) – Deploying the Cats vs Dogs Application on Kubernetes",
     "Kubernetes Deployment, Service, resource limits, scaling and rolling update"),
    ("Q1b", "Question 1 (b) – Jobs, CronJobs, ConfigMaps, Secrets and Helm",
     "Jobs, CronJobs, ConfigMaps, Secrets and Helm chart deployment"),
    ("Q2a", "Question 2 (a) – Automated CI/CD Pipeline for the Cats vs Dogs Application",
     "CI/CD pipeline with GitHub Actions, Docker Hub and Kubernetes"),
    ("Q2b", "Question 2 (b) – Application Monitoring with Prometheus, Alertmanager and Grafana",
     "Monitoring and alerting with Prometheus, Alertmanager and Grafana"),
    ("Q3", "Question 3 – Node.js Application with Git, GitHub Actions, Docker and Docker Compose",
     "Git, GitHub Actions, Docker Hub and Docker Compose with Node.js and MongoDB"),
]

CAPTIONS = {
    "Q1a": {
        1: "Application smoke tests passing (node app/test.js)",
        2: "Docker images cats-dogs:v1 and cats-dogs:v2 built",
        3: "Deployment created with 2 replicas – kubectl get deployments and kubectl get pods",
        4: "NodePort Service created and the /health endpoint answering on port 30080",
        5: "CPU and memory requests and limits applied to the containers",
        6: "Application accessible in the browser – version v1",
        7: "Deployment scaled from 2 to 4 replicas",
        8: "Rolling update to cats-dogs:v2 and rollout history",
        9: "Deployment status and pods verified after the update",
        10: "Application accessible in the browser after the update – version v2",
    },
    "Q1b": {
        1: "ConfigMap and Secret created (Secret values are not displayed)",
        2: "ConfigMap and Secret injected into the pods without rebuilding the image",
        3: "Application showing the ConfigMap title and theme in the browser",
        4: "Job completed – one-time warm-up and health-check task",
        5: "CronJob created and a manual run completed",
        6: "Helm chart structure and helm lint result",
        7: "Helm chart packaged and installed as release cats-dogs-release (revision 1)",
        8: "Helm release revision 1 in the browser",
        9: "Helm release upgraded with modified values (revision 2)",
        10: "Helm release revision 2 in the browser with the updated configuration",
        11: "kubectl get jobs, kubectl get cronjobs, helm list and helm history",
    },
    "Q2a": {
        1: "Pipeline definition – .github/workflows/cicd.yml",
        2: "Developer change committed and pushed to main, triggering the pipeline",
        3: "GitHub Actions run history of the CI/CD pipeline",
        4: "Pipeline run #5 – all stages successful",
        5: "Images published to Docker Hub with version tags",
        6: "Docker Hub tags page for evanjohnmathew/cats-dogs",
        7: "Kubernetes Deployment updated by the pipeline – rollout history and running image",
        8: "Deploy stage executed on the self-hosted runner (runner log excerpt)",
        9: "Application accessible after the pipeline deployment",
    },
    "Q2b": {
        1: "Cats vs Dogs application running on Kubernetes (from Question 1 (a))",
        2: "Application reachable in the browser before monitoring",
        3: "Helm values for Prometheus, exporters and Grafana",
        4: "Alertmanager configuration – team=ops routed to the ops-team webhook",
        5: "Alert rules (PrometheusRule)",
        6: "Ops-team notification receiver (webhook)",
        7: "Prometheus, Alertmanager, Grafana and exporters installed with Helm",
        8: "Monitoring components and exporters running",
        9: "Prometheus ready and first scrapes completed",
        10: "Prometheus scrape targets – kube-state-metrics, kubelet/cAdvisor and node-exporter",
        11: "Prometheus Targets page",
        12: "Prometheus query – available replicas (kube-state-metrics)",
        13: "Prometheus query – CPU usage per pod (cAdvisor)",
        14: "Live Prometheus configuration (prometheus.yml) exported",
        15: "Prometheus Configuration page",
        16: "Alert rules and the ops-team notification receiver applied",
        17: "Alert rules loaded in Prometheus (inactive while the application is healthy)",
        18: "Prometheus Alerts page – all Cats vs Dogs rules inactive",
        19: "Live Alertmanager configuration (alertmanager.yml) exported",
        20: "Alertmanager Status page showing the loaded configuration",
        21: "Grafana dashboard loaded from a ConfigMap by the Grafana sidecar",
        22: "Baseline CPU and memory per pod under normal traffic",
        23: "Grafana dashboard – healthy baseline",
        24: "Simulated outage – application scaled to 0 replicas",
        25: "Application not reachable in the browser during the outage",
        26: "CatsDogsAppDown pending, then firing",
        27: "Alertmanager received the alert and routed it to ops-team",
        28: "Prometheus Alerts page – CatsDogsAppDown firing",
        29: "Alertmanager UI – CatsDogsAppDown active",
        30: "Notification delivered to the ops-team webhook",
        31: "Grafana dashboard during the outage",
        32: "Recovery – replicas restored",
        33: "Application reachable again after recovery",
        34: "CatsDogsAppDown cleared and RESOLVED notification sent",
        35: "Grafana dashboard after recovery",
        36: "Traffic-spike Job definition",
        37: "Resource issue – 3-minute traffic spike started",
        38: "CPU and memory per pod under load",
        39: "CPU threshold alert CatsDogsHighCPU firing",
        40: "Prometheus Alerts page during the traffic spike",
        41: "Prometheus query – CPU per pod during the spike",
        42: "Alertmanager UI during the traffic spike",
        43: "Grafana dashboard during the traffic spike",
        44: "Spike over – CPU back to normal and alerts resolved",
        45: "Grafana dashboard – full run (outage and traffic spike)",
        46: "Final state of the application and monitoring stack",
    },
    "Q3": {
        1: "Git configured locally and the project connected to GitHub",
        2: "Feature branch created, code change committed and pushed",
        3: "Local main synchronised after the Pull Request merge",
        4: "Pull Request #1 merged on GitHub",
        5: "Successful GitHub Actions workflow runs (Q3 Task Board CI)",
        6: "GitHub Actions workflow run detail – all steps passed",
        7: "Docker image built, tagged and pushed to Docker Hub",
        8: "Docker Hub repository evanjohnmathew/task-board",
        9: "docker-compose.yml contents, validated with docker compose config",
        10: "Containers started with Docker Compose – docker compose ps",
        11: "Custom bridge network and service-name DNS; MongoDB not exposed to the host",
        12: "Application verified – health check and tasks stored in MongoDB",
        13: "Task Board running in the browser",
        14: "Persistent storage test – data survives removing and recreating the containers",
        15: "Task Board in the browser after recreating the containers",
    },
}

# Q2b's README has no inline images: its screenshots are placed before these lines.
Q2B_GROUPS = {
    "## Task 2": [(None, range(1, 16))],
    "## Task 3": [(None, range(16, 21))],
    "## Task 4": [(None, range(21, 24))],
    "### Observed behaviour": [("Scenario A – screenshots", range(24, 36)),
                               ("Scenario B – screenshots", range(36, 47))],
}

FILES = {
    "Q1a": ["yaml/namespace.yaml", "yaml/deployment.yaml", "yaml/service.yaml"],
    "Q1b": ["yaml/job.yaml", "yaml/cronjob.yaml", "yaml/configmap.yaml", "yaml/secret.yaml",
            "yaml/deployment-with-config.yaml", "helm-chart/cats-dogs/Chart.yaml",
            "helm-chart/cats-dogs/values.yaml", "helm-chart/values-upgrade.yaml",
            "helm-chart/cats-dogs/templates/deployment.yaml", "helm-chart/cats-dogs/templates/service.yaml",
            "helm-chart/cats-dogs/templates/configmap.yaml", "helm-chart/cats-dogs/templates/secret.yaml",
            "helm-chart/cats-dogs/templates/NOTES.txt"],
    "Q2a": ["cicd.yml"],
    "Q2b": ["config/kube-prometheus-values.yaml", "config/catsdogs-alert-rules.yaml",
            "config/alertmanager-config.yaml", "config/ops-webhook.yaml", "config/load-generator.yaml"],
    "Q3": ["project/Dockerfile", "project/docker-compose.yml", "project/q3-ci.yml"],
}

STUDENT = [
    ("01_dockerhub_token_github_secret.png", "Docker Hub access token saved as the GitHub repository secret DOCKERHUB_TOKEN (Question 2 (a))"),
    ("02_runner_folder_created.png", "Self-hosted runner – folder C:\\actions-runner created (Question 2 (a))"),
    ("03_runner_downloaded.png", "Self-hosted runner – runner package downloaded (Question 2 (a))"),
    ("04_runner_extract_and_config.png", "Self-hosted runner – checksum verified, package extracted and config.cmd started; registration token hidden (Question 2 (a))"),
    ("05_runner_registered.png", "Self-hosted runner DESKTOP-OQI4TH7 registered with labels self-hosted, Windows, X64 (Question 2 (a))"),
    ("06_pr_merged_github.png", "Pull Request “Add delete button to remove tasks” merged from feature/delete-task into main (Question 3)"),
]

# ---------------------------------------------------------------- low-level XML helpers
ORDER = {
    "pPr": ["pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
            "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
            "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
            "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
            "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
            "sectPr", "pPrChange"],
    "tblPr": ["tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize",
              "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar", "tblLook"],
    "tcPr": ["cnfStyle", "tcW", "gridSpan", "hMerge", "vMerge", "tcBorders", "shd", "noWrap", "tcMar",
             "textDirection", "tcFitText", "vAlign", "hideMark"],
    "trPr": ["cnfStyle", "divId", "gridBefore", "gridAfter", "wBefore", "wAfter", "cantSplit", "trHeight",
             "tblHeader", "tblCellSpacing", "jc", "hidden"],
}


def el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items():
        e.set(qn(f"w:{k}"), str(v))
    return e


def put(parent, child):
    """Insert child into parent in schema order, replacing an existing element with the same tag."""
    kind = parent.tag.split("}")[1]
    name = child.tag.split("}")[1]
    for old in parent.findall(child.tag):
        parent.remove(old)
    order = ORDER[kind]
    idx = order.index(name)
    for sib in parent:
        sname = sib.tag.split("}")[1]
        if sname in order and order.index(sname) > idx:
            sib.addprevious(child)
            return child
    parent.append(child)
    return child


def borders(tag, sides, sz=4, color="BFC7D5", space=0):
    b = OxmlElement(tag)
    for side in sides:
        b.append(el(f"w:{side}", val="single", sz=sz, space=space, color=color))
    return b


def shade(fill):
    return el("w:shd", val="clear", color="auto", fill=fill)


def set_fonts(rpr_owner_element, name):
    rpr = rpr_owner_element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rf.attrib.pop(qn(f"w:{a}"), None)
    for a in ("ascii", "hAnsi", "cs", "eastAsia"):
        rf.set(qn(f"w:{a}"), name)


def field(par, instr, placeholder="1"):
    def r(child):
        run = par.add_run()
        run._r.append(child)
        return run
    r(el("w:fldChar", fldCharType="begin"))
    it = OxmlElement("w:instrText")
    it.set(qn("xml:space"), "preserve")
    it.text = f" {instr} "
    r(it)
    r(el("w:fldChar", fldCharType="separate"))
    par.add_run(placeholder)
    r(el("w:fldChar", fldCharType="end"))


def hyperlink(par, text, url, size=None):
    rid = par.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), rid)
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    rpr.append(el("w:color", val="0563C1"))
    if size:
        rpr.append(el("w:sz", val=int(size * 2)))
    rpr.append(el("w:u", val="single"))
    r.append(rpr)
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    h.append(r)
    par._p.append(h)


# ---------------------------------------------------------------- document setup
def setup(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = Cm(2)
    s.top_margin, s.bottom_margin = Cm(2.2), Cm(2)
    s.header_distance = s.footer_distance = Cm(1)
    s.different_first_page_header_footer = True

    st = doc.styles
    normal = st["Normal"]
    set_fonts(normal.element, "Calibri")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(DARK)
    pf = normal.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(6), 1.12

    for name, size, color, before, after in (("Heading 1", 18, NAVY, 0, 14), ("Heading 2", 13.5, BLUE, 16, 6),
                                             ("Heading 3", 11.5, NAVY, 12, 4)):
        h = st[name]
        set_fonts(h.element, "Calibri")
        h.font.size, h.font.bold, h.font.italic = Pt(size), True, False
        h.font.color.rgb = RGBColor.from_string(color)
        f = h.paragraph_format
        f.space_before, f.space_after, f.keep_with_next, f.line_spacing = Pt(before), Pt(after), True, 1.0
    h1 = st["Heading 1"]
    h1.paragraph_format.page_break_before = True
    put(h1.element.get_or_add_pPr(), borders("w:pBdr", ["bottom"], sz=12, color=NAVY, space=6))

    lb = st["List Bullet"]
    lb.paragraph_format.space_after = Pt(3)

    for name in ("Header", "Footer"):
        set_fonts(st[name].element, "Calibri")
        st[name].font.size = Pt(8.5)
        st[name].font.color.rgb = RGBColor.from_string(GREY)

    hp = s.header.paragraphs[0]
    tabs = OxmlElement("w:tabs")   # clear the Header style's centre/right stops, keep one at the margin
    tabs.append(el("w:tab", val="clear", pos=4680))
    tabs.append(el("w:tab", val="clear", pos=9360))
    tabs.append(el("w:tab", val="right", pos=int(TEXT_W.twips)))
    put(hp._p.get_or_add_pPr(), tabs)
    hp.add_run("DevOps (MCA523-5) – End Trimester Examination, December 2026\tEvan John Mathew")
    put(hp._p.get_or_add_pPr(), borders("w:pBdr", ["bottom"], sz=4, color="BFC7D5", space=4))

    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.add_run("Page ")
    field(fp, "PAGE")
    fp.add_run(" of ")
    field(fp, "NUMPAGES")


# ---------------------------------------------------------------- inline text
TOKEN = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\)|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*])|https?://[^\s)|]+)")


def code_run(par, text, size):
    r = par.add_run(text)
    set_fonts(r._r, "Consolas")
    r.font.size = Pt(size - 1)
    r.font.color.rgb = RGBColor.from_string("9A2A2A")
    return r


def inline(par, text, q=None, size=10.5, bold=False, italic=False):
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            inline(par, part[2:-2], q, size, True, italic)
        elif part.startswith("`") and part.endswith("`"):
            body = part[1:-1]
            ref = re.fullmatch(r"(?:screenshots/)?(\d{2})(?:_[a-z0-9_]+)?(?:\.(?:png|txt))?", body)
            if q == "Q2b" and ref:
                r = par.add_run(f"Fig. Q2b-{ref.group(1)}")
                r.bold, r.italic = bold, italic
            else:
                r = code_run(par, body, size)
                r.bold = bold
        elif part.startswith("["):
            m = re.fullmatch(r"\[([^\]]+)\]\(([^)]+)\)", part)
            label, url = m.group(1), m.group(2)
            shot = re.search(r"screenshots/(\d{2})_", url)
            if url.startswith("http"):
                hyperlink(par, label, url, size)
            elif shot and q:
                r = par.add_run(f"Fig. {q}-{shot.group(1)}")
                r.bold = bold
            elif url.startswith("#"):
                r = par.add_run(label)
                r.bold, r.italic = bold, italic
            else:
                code_run(par, label.strip("`"), size)
        elif part.startswith("http"):
            url = part.rstrip(".,;:")
            if "localhost" in url or "127.0.0.1" in url:
                r = par.add_run(url)
            else:
                hyperlink(par, url, url, size)
            if len(url) < len(part):
                par.add_run(part[len(url):])
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            inline(par, part[1:-1], q, size, bold, True)
        else:
            r = par.add_run(part)
            r.bold, r.italic = bold, italic
            if size != 10.5:
                r.font.size = Pt(size)


# ---------------------------------------------------------------- blocks
def code_block(doc, text, size=8):
    p = doc.add_paragraph()
    r = p.add_run(text.rstrip("\n"))
    set_fonts(r._r, "Consolas")
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string("1F2328")
    f = p.paragraph_format
    f.space_before, f.space_after, f.line_spacing = Pt(2), Pt(10), 1.0
    f.left_indent = f.right_indent = Cm(0.1)
    f.keep_together = text.count("\n") < 45   # long files may flow across pages; short blocks never split
    ppr = p._p.get_or_add_pPr()
    put(ppr, borders("w:pBdr", ["top", "left", "bottom", "right"], sz=4, color="D0D7DE", space=4))
    put(ppr, shade("F6F8FA"))


def table(doc, rows, q=None, widths=None):
    ncol = max(len(r) for r in rows)
    t = doc.add_table(rows=len(rows), cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblpr = t._tbl.tblPr
    put(tblpr, el("w:tblW", w=5000, type="pct"))
    put(tblpr, borders("w:tblBorders", ["top", "left", "bottom", "right", "insideH", "insideV"]))
    put(tblpr, el("w:tblLayout", type="autofit"))
    mar = OxmlElement("w:tblCellMar")
    for side, v in (("top", 45), ("left", 100), ("bottom", 45), ("right", 100)):
        mar.append(el(f"w:{side}", w=v, type="dxa"))
    put(tblpr, mar)
    for ri, row in enumerate(rows):
        tr = t.rows[ri]._tr
        trpr = tr.get_or_add_trPr()
        put(trpr, OxmlElement("w:cantSplit"))
        if ri == 0:
            put(trpr, OxmlElement("w:tblHeader"))
        for ci in range(ncol):
            cell = t.cell(ri, ci)
            text = row[ci] if ci < len(row) else ""
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.line_spacing = 1.0
            if widths:
                cell.width = widths[ci]
            tcpr = cell._tc.get_or_add_tcPr()
            if len(rows) <= 15 and ri < len(rows) - 1:
                par.paragraph_format.keep_with_next = True   # short tables stay on one page
            if ri == 0:
                put(tcpr, shade(NAVY))
                r = par.add_run(re.sub(r"[*`]", "", text))
                r.bold, r.font.size = True, Pt(9.5)
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                if ri % 2 == 0:
                    put(tcpr, shade("F3F6FA"))
                inline(par, text, q, size=9.5)
    after = doc.add_paragraph()
    after.paragraph_format.space_after = Pt(4)
    after.paragraph_format.line_spacing = 0.8
    return t


FIG_COUNT = [0]


def figure(doc, path, label, caption):
    w, h = Image.open(path).size
    width = TEXT_W
    if width * h / w > MAX_IMG_H:
        width = Emu(int(MAX_IMG_H * w / h))
    doc.add_picture(str(path), width=width)
    pic_par = doc.paragraphs[-1]
    pic_par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = pic_par.paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(6), Pt(3), True
    sppr = pic_par._p.xpath(".//pic:spPr")[0]
    ln = OxmlElement("a:ln")
    ln.set("w", "9525")
    fill = OxmlElement("a:solidFill")
    clr = OxmlElement("a:srgbClr")
    clr.set("val", "BFC7D5")
    fill.append(clr)
    ln.append(fill)
    sppr.append(ln)
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(12)
    r = cap.add_run(f"Figure {label}")
    r.bold, r.font.size = True, Pt(9)
    r.font.color.rgb = RGBColor.from_string(NAVY)
    r = cap.add_run(f"  {caption}")
    r.font.size, r.italic = Pt(9), True
    r.font.color.rgb = RGBColor.from_string("444444")
    FIG_COUNT[0] += 1


def shots(q):
    return {int(p.name[:2]): p for p in (SUB / q / "screenshots").glob("[0-9][0-9]_*.png")}


# ---------------------------------------------------------------- README -> document
def render_readme(doc, q, title):
    doc.add_heading(title, level=1)
    lines = (SUB / q / "README.md").read_text(encoding="utf-8").splitlines()[1:]
    pngs, used = shots(q), set()
    i = 0
    while i < len(lines):
        s = lines[i].rstrip()
        if q == "Q2b":
            for key, groups in Q2B_GROUPS.items():
                if s.startswith(key):
                    for sub, nums in groups:
                        if sub:
                            doc.add_heading(sub, level=3)
                        for n in nums:
                            figure(doc, pngs[n], f"Q2b-{n:02d}", CAPTIONS["Q2b"][n])
                            used.add(n)
        if not s.strip() or re.fullmatch(r"\s*(-{3,}|\*{3,})\s*", s):
            pass
        elif s.lstrip().startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            code_block(doc, "\n".join(code))
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", c) for c in cells):
                    rows.append(cells)
                i += 1
            i -= 1
            table(doc, rows, q)
        elif m := re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", s.strip()):
            n = int(pathlib.Path(m.group(2)).name[:2])
            figure(doc, SUB / q / m.group(2), f"{q}-{n:02d}", CAPTIONS[q][n])
            used.add(n)
        elif m := re.match(r"(#{2,4}) (.*)", s):
            doc.add_heading(re.sub(r"[*`]", "", m.group(2)).strip(), level=min(len(m.group(1)), 3))
        elif re.match(r"\s*[-*] ", s):
            p = doc.add_paragraph(style="List Bullet")
            inline(p, s.strip()[2:], q)
        elif m := re.match(r"\s*(\d+)\. (.*)", s):
            p = doc.add_paragraph()
            pf = p.paragraph_format
            pf.left_indent, pf.first_line_indent, pf.space_after = Cm(0.75), Cm(-0.5), Pt(3)
            pf.tab_stops.add_tab_stop(Cm(0.75))
            p.add_run(f"{m.group(1)}.\t")
            inline(p, m.group(2), q)
        elif s.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.6)
            inline(p, s.lstrip("> "), q, italic=True)
        else:
            p = doc.add_paragraph()
            inline(p, s.strip(), q)
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if nxt and not re.match(r"[#|!`>-]|\d+\. ", nxt):
                p.paragraph_format.space_after = Pt(2)
            if s.rstrip().endswith(":"):
                p.paragraph_format.keep_with_next = True
        i += 1
    missing = sorted(set(pngs) - used)
    if missing:
        raise SystemExit(f"{q}: screenshots not placed: {missing}")


def tree(paths):
    lines, root = [], {}
    for p in paths:
        node = root
        for part in p.split("/"):
            node = node.setdefault(part, {})

    def walk(node, prefix):
        items = sorted(node.items(), key=lambda kv: (not kv[1], kv[0].lower()))
        for k, (name, child) in enumerate(items):
            last = k == len(items) - 1
            lines.append(f"{prefix}{'└── ' if last else '├── '}{name}{'/' if child else ''}")
            walk(child, prefix + ("    " if last else "│   "))
    if len(root) == 1:
        (top, sub), = root.items()
        lines.append(f"{top}/")
        walk(sub, "")
    else:
        walk(root, "")
    return "\n".join(lines)


def render_files(doc, q):
    doc.add_heading("Submitted configuration files" if q != "Q3" else "Submitted project files", level=2)
    p = doc.add_paragraph()
    inline(p, f"The complete files submitted for this question are reproduced below. Paths are relative to "
              f"`Submission/{q}/` in the GitHub repository.", q)
    if q == "Q1b":
        doc.add_heading("Helm chart directory", level=3)
        files = sorted(str(x.relative_to(SUB / q)).replace("\\", "/")
                       for x in (SUB / q / "helm-chart").rglob("*") if x.is_file())
        code_block(doc, tree(files), size=8.5)
    for rel in FILES[q]:
        doc.add_heading(rel, level=3)
        code_block(doc, (SUB / q / rel).read_text(encoding="utf-8"))
    if q == "Q2b":
        prom = (SUB / q / "config/prometheus.yml").read_text(encoding="utf-8")
        doc.add_heading("config/prometheus.yml (excerpt)", level=3)
        p = doc.add_paragraph()
        inline(p, "The live Prometheus configuration generated by the Prometheus Operator from the Helm values. "
                  "The full file (54 KB) is in the `config` folder; shown here are the global and alerting "
                  "settings and the list of scrape jobs.", q)
        jobs = re.findall(r"job_name:\s*(\S+)", prom)
        code_block(doc, prom.split("scrape_configs:")[0].rstrip() + "\nscrape_configs:\n"
                   + "\n".join(f"- job_name: {j}" for j in jobs))
        dash = json.loads((SUB / q / "config/catsdogs-dashboard.json").read_text(encoding="utf-8"))
        doc.add_heading("config/catsdogs-dashboard.json (panel summary)", level=3)
        rows = [["#", "Panel", "Type"]] + [[str(k), pnl.get("title", ""), pnl.get("type", "")]
                                           for k, pnl in enumerate(dash.get("panels", []), 1)]
        table(doc, rows, q)


# ---------------------------------------------------------------- cover + contents
def cover(doc):
    def line(text, size, bold=False, color=DARK, after=0, before=0, align=WD_ALIGN_PARAGRAPH.CENTER, spacing=None):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
        r = p.add_run(text)
        r.font.size, r.bold = Pt(size), bold
        r.font.color.rgb = RGBColor.from_string(color)
        if spacing:
            r._r.get_or_add_rPr().append(el("w:spacing", val=spacing))
        return p

    line("CHRIST (Deemed to be University), Bangalore", 15, True, NAVY, before=36)
    line("Department of Computer Science", 12, False, BLUE, after=4)
    line("Master of Computer Applications  ·  PG V Trimester", 10.5, False, GREY, after=60)
    line("END TRIMESTER EXAMINATION  ·  DECEMBER 2026", 10, True, GREY, after=10, spacing=40)
    line("DevOps", 34, True, NAVY, after=2)
    line("Practical Submission Report", 20, False, BLUE, after=6)
    p = line("Course Code MCA523-5", 11, False, GREY, after=30)
    put(p._p.get_or_add_pPr(), borders("w:pBdr", ["bottom"], sz=18, color=NAVY, space=14))

    details = [["Item", "Details"],
               ["Student", "**Evan John Mathew**"],
               ["Programme", "Master of Computer Applications (MCA), PG V Trimester"],
               ["Course", "DevOps (MCA523-5)"],
               ["GitHub repository", "https://github.com/EvanJohnMathew/DevOps_ETE"],
               ["Docker Hub images", "https://hub.docker.com/r/evanjohnmathew/cats-dogs  \nhttps://hub.docker.com/r/evanjohnmathew/task-board"],
               ["Date of submission", "14 December 2026"]]
    t = table(doc, [details[0]] + [[a, b.split("  \n")[0]] for a, b in details[1:]], widths=[Cm(4.2), Cm(12.8)])
    # second Docker Hub link on its own line inside the same cell
    cell = t.cell(5, 1)
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    hyperlink(p, "https://hub.docker.com/r/evanjohnmathew/task-board",
              "https://hub.docker.com/r/evanjohnmathew/task-board", 9.5)
    for r in range(1, len(details)):
        for run in t.cell(r, 0).paragraphs[0].runs:
            run.bold = True

    doc.add_paragraph().paragraph_format.space_after = Pt(8)
    rows = [["Question", "Topic"]] + [[title.split(" – ")[0].replace("Question ", ""), topic]
                                     for _, title, topic in QUESTIONS]
    table(doc, rows, widths=[Cm(3), Cm(14)])


def contents(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    p = doc.add_paragraph()
    r = p.add_run("Contents")
    r.bold, r.font.size = True, Pt(18)
    r.font.color.rgb = RGBColor.from_string(NAVY)
    p.paragraph_format.space_after = Pt(14)
    put(p._p.get_or_add_pPr(), borders("w:pBdr", ["bottom"], sz=12, color=NAVY, space=6))
    toc = doc.add_paragraph()
    field(toc, 'TOC \\o "1-2" \\h \\z \\u', "Table of contents – updated when the document is exported.")
    note = doc.add_paragraph()
    note.paragraph_format.space_before = Pt(18)
    inline(note, "**About this report.** Each question starts on a new page with a step-by-step explanation, "
                 "the evidence screenshots and the complete submitted files. Figures are labelled with the "
                 "question and step number, so **Figure Q2b-24** is step 24 of Question 2 (b), and the same "
                 "number appears in the screenshot file name in the repository. Secret values are never shown: "
                 "Kubernetes Secrets contain placeholders and the runner registration token is hidden.", size=9.5)


def main():
    doc = Document()
    cp = doc.core_properties
    cp.author = cp.last_modified_by = "Evan John Mathew"
    cp.title = "DevOps (MCA523-5) – Practical Submission Report"
    cp.subject = "End Trimester Examination, December 2026"
    cp.comments = cp.keywords = ""
    setup(doc)
    cover(doc)
    contents(doc)
    for q, title, _ in QUESTIONS:
        render_readme(doc, q, title)
        render_files(doc, q)
    doc.add_heading("Appendix – Screenshots Taken by the Student", level=1)
    p = doc.add_paragraph()
    inline(p, "These screenshots were taken on my own screen while creating the Docker Hub secret, registering "
              "the self-hosted GitHub Actions runner used by the deploy stage of Question 2 (a), and merging "
              "the Pull Request for Question 3.")
    for k, (name, cap) in enumerate(STUDENT, 1):
        figure(doc, SUB / "Student_Screenshots" / name, f"A-{k:02d}", cap)
    doc.save(OUT)
    print(f"saved {OUT} – {FIG_COUNT[0]} figures")


if __name__ == "__main__":
    main()
