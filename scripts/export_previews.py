#!/usr/bin/env python3
"""Export PNG and PDF previews for a rendered SVG.

Strategy, in order:
  1. cairosvg (python module)           -> PNG + PDF, pixel-faithful to SVG
  2. rsvg-convert (binary)              -> PNG + PDF
  3. headless chromium/chrome/msedge    -> PNG (screenshot) + PDF (print)
  4. matplotlib from the same scene.json -> PNG + PDF (fallback preview)

Writes export_report.json with the engine actually used for each file and
the produced file sizes. Never fabricates success: if a step fails, it tries
the next; the report records what happened.

Usage: python3 export_previews.py scene.json figure.svg out_dir/
"""
import json
import os
import shutil
import subprocess
import sys


def run(cmd, timeout=180):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout or "") + (r.stderr or "")
    except Exception as exc:  # noqa: BLE001 - any failure falls through
        return False, str(exc)


def try_cairosvg(svg, outdir):
    try:
        import cairosvg  # noqa: F401
    except ImportError:
        return None
    png = os.path.join(outdir, "figure.png")
    pdf = os.path.join(outdir, "figure.pdf")
    try:
        import cairosvg as cv
        cv.svg2png(url=svg, write_to=png, scale=2.0)
        cv.svg2pdf(url=svg, write_to=pdf)
        return {"png": "cairosvg", "pdf": "cairosvg"}
    except Exception as exc:
        print("cairosvg failed: %s" % exc)
        return None


def try_rsvg(svg, outdir):
    exe = shutil.which("rsvg-convert")
    if not exe:
        return None
    png = os.path.join(outdir, "figure.png")
    pdf = os.path.join(outdir, "figure.pdf")
    ok1, _ = run([exe, "-z", "2", "-o", png, svg])
    ok2, _ = run([exe, "-f", "pdf", "-o", pdf, svg])
    if ok1 and ok2:
        return {"png": "rsvg-convert", "pdf": "rsvg-convert"}
    print("rsvg-convert failed")
    return None


def try_chromium(svg, outdir):
    exe = None
    for name in ("chromium", "chromium-browser", "google-chrome",
                 "google-chrome-stable", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            exe = p
            break
    if not exe:
        return None
    png = os.path.join(outdir, "figure.png")
    pdf = os.path.join(outdir, "figure.pdf")
    url = "file://" + os.path.abspath(svg)
    ok1, msg1 = run([exe, "--headless", "--disable-gpu", "--no-sandbox",
                     "--hide-scrollbars", "--force-device-scale-factor=2",
                     "--screenshot=" + os.path.abspath(png),
                     "--window-size=1600,1200", url])
    ok2, msg2 = run([exe, "--headless", "--disable-gpu", "--no-sandbox",
                     "--print-to-pdf=" + os.path.abspath(pdf), url])
    if ok1 and ok2:
        return {"png": "chromium", "pdf": "chromium"}
    print("chromium failed: %s %s" % (msg1[:200], msg2[:200]))
    return None


def try_matplotlib(scene, outdir):
    here = os.path.dirname(os.path.abspath(__file__))
    png = os.path.join(outdir, "figure.png")
    pdf = os.path.join(outdir, "figure.pdf")
    ok, msg = run([sys.executable, os.path.join(here, "render_mpl.py"),
                   scene, png, pdf], timeout=300)
    if ok:
        return {"png": "matplotlib", "pdf": "matplotlib"}
    print("matplotlib fallback failed: %s" % msg[:300])
    return None


def main():
    if len(sys.argv) != 4:
        raise SystemExit("usage: python3 export_previews.py scene.json figure.svg out_dir/")
    scene, svg, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(outdir, exist_ok=True)
    if not os.path.exists(svg):
        raise SystemExit("SVG not found: %s" % svg)
    result = {}
    for fn in (try_cairosvg, try_rsvg, try_chromium):
        r = fn(svg, outdir)
        if r:
            result = r
            break
    if not result:
        r = try_matplotlib(scene, outdir)
        if r:
            result = r
    report = {
        "svg": os.path.basename(svg),
        "engines": result,
        "files": {},
    }
    for name in ("figure.png", "figure.pdf"):
        p = os.path.join(outdir, name)
        if os.path.exists(p):
            report["files"][name] = {"bytes": os.path.getsize(p)}
        else:
            report["files"][name] = {"bytes": 0, "missing": True}
    with open(os.path.join(outdir, "export_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(json.dumps(report, indent=2))
    if not result:
        raise SystemExit("no export engine produced PNG/PDF")


if __name__ == "__main__":
    main()
