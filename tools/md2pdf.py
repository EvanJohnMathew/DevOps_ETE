"""Convert a README.md (with relative image links) to PDF via headless Chrome.

usage: python md2pdf.py <README.md> <out.pdf>
"""
import os
import pathlib
import subprocess
import sys

import markdown

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CSS = """body{font-family:Segoe UI,Arial;max-width:1000px;margin:auto;font-size:13px;line-height:1.45}
img{max-width:100%;border:1px solid #ccc;margin:6px 0}table{border-collapse:collapse}
td,th{border:1px solid #bbb;padding:4px 8px}code,pre{background:#f3f3f3}pre{padding:8px;white-space:pre-wrap}
h1{border-bottom:2px solid #333}h2{border-bottom:1px solid #ccc;margin-top:28px}"""


def main():
    src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    body = markdown.markdown(src.read_text(encoding="utf-8"), extensions=["tables", "fenced_code"])
    html = src.with_suffix(".tmp.html")
    html.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><style>{CSS}</style></head>"
                    f"<body>{body}</body></html>", encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={out}", html.as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    os.remove(html)
    print(f"saved {out} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
