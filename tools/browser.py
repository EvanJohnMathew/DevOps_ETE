"""Screenshot a URL with headless Chrome and add a caption bar showing the URL and time.

usage: python browser.py <url> <out.png> [width height]
"""
import datetime
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def main():
    url, out = sys.argv[1], os.path.abspath(sys.argv[2])
    w, h = (sys.argv[3], sys.argv[4]) if len(sys.argv) > 4 else ("1280", "720")
    raw = out + ".raw.png"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={w},{h}", f"--screenshot={raw}", url],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    page = Image.open(raw)
    bar = 40
    img = Image.new("RGB", (page.width, page.height + bar), "#dee1e6")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([10, 6, page.width - 10, bar - 6], radius=14, fill="#ffffff")
    f = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 15)
    d.text((26, 10), url, font=f, fill="#202124")
    ts = datetime.datetime.now().strftime("%d-%b-%Y %H:%M:%S")
    d.text((page.width - 26 - f.getlength(ts), 10), ts, font=f, fill="#5f6368")
    img.paste(page, (0, bar))
    img.save(out)
    page.close()
    os.remove(raw)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
