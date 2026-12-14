"""Run one documented step: execute commands, save output to .txt and a terminal screenshot .png.

usage: python step.py <out_dir> <name> "<step title>" "<cmd1>" ["<cmd2>" ...]
Commands run in PowerShell from the current working directory.
"""
import datetime
import os
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

FONT = ImageFont.truetype("C:/Windows/Fonts/consola.ttf", 15)
BOLD = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 15)
TITLE_FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 14)
COLS, LINE_H, PAD, BAR = 150, 19, 14, 34
BG, FG, PROMPT, CMD, BARBG = "#0c0c0c", "#cccccc", "#3a96dd", "#f9f1a5", "#1f1f1f"


def run(cmd):
    p = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return p.stdout.decode("utf-8", "replace").replace("\r\n", "\n").rstrip("\n")


def render(lines, title, path):
    # lines: list of (kind, text); kind in prompt/out
    wrapped = []
    for kind, text in lines:
        for part in (textwrap.wrap(text, COLS, replace_whitespace=False, drop_whitespace=False) or [""]):
            wrapped.append((kind, part))
    w = PAD * 2 + int(FONT.getlength("M") * COLS)
    h = BAR + PAD * 2 + LINE_H * len(wrapped)
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w, BAR], fill=BARBG)
    d.text((PAD, 8), f"Windows PowerShell  —  {title}", font=TITLE_FONT, fill="#ffffff")
    ts = datetime.datetime.now().strftime("%d-%b-%Y %H:%M:%S")
    d.text((w - PAD - TITLE_FONT.getlength(ts), 8), ts, font=TITLE_FONT, fill="#aaaaaa")
    y = BAR + PAD
    for kind, text in wrapped:
        if kind == "prompt":
            pre = f"PS {os.getcwd()}> "
            if text.startswith(pre):
                d.text((PAD, y), pre, font=BOLD, fill=PROMPT)
                d.text((PAD + FONT.getlength(pre), y), text[len(pre):], font=BOLD, fill=CMD)
            else:
                d.text((PAD, y), text, font=BOLD, fill=CMD)
        else:
            d.text((PAD, y), text, font=FONT, fill=FG)
        y += LINE_H
    img.save(path)


def main():
    out_dir, name, title, cmds = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    os.makedirs(out_dir, exist_ok=True)
    lines, txt = [], [f"# {title}", ""]
    for c in cmds:
        out = run(c)
        lines.append(("prompt", f"PS {os.getcwd()}> {c}"))
        lines += [("out", l) for l in out.split("\n")] if out else []
        lines.append(("out", ""))
        txt += [f"PS> {c}", out, ""]
        print(f"PS> {c}\n{out}\n")
    with open(os.path.join(out_dir, name + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(txt))
    render(lines, title, os.path.join(out_dir, name + ".png"))


if __name__ == "__main__":
    main()
