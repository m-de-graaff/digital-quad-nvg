#!/usr/bin/env python3
"""Joins the research notes into one self-contained HTML file (images embedded as base64)."""
import base64, os, re
import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DOCS = ["README.md", "01_research/01_real_gpnvg_reference.md", "01_research/02_components.md", "01_research/03_image_clarity.md",
        "01_research/04_risks_and_open_questions.md", "01_research/05_design_history.md", "02_shopping_list/shopping_list.md",
        "03_design/current_v0.4.1/BUILD_NOTES.md"]
CSS = """body{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif;max-width:980px;margin:32px auto;padding:0 20px;color:#191919;line-height:1.5}
h1{border-bottom:2px solid #ddd;padding-bottom:6px;margin-top:56px}h2{margin-top:32px}img{max-width:100%;height:auto;border:1px solid #e6e6e6}
table{border-collapse:collapse;margin:12px 0}th,td{border:1px solid #d0d0d0;padding:5px 9px;text-align:left;vertical-align:top}th{background:#f3f3f3}
code{background:#f3f3f3;padding:1px 4px;border-radius:3px}em{color:#555}nav a{display:block}a{color:#1a56b0}"""


def embed(html, base):
    def sub(m):
        path = os.path.normpath(os.path.join(base, m.group(1)))
        with open(path, "rb") as f:
            return 'src="data:image/png;base64,' + base64.b64encode(f.read()).decode() + '"'
    return re.sub(r'src="([^"]+\.png)"', sub, html)


parts, toc = [], []
for i, d in enumerate(DOCS):
    text = open(os.path.join(ROOT, d), encoding="utf-8").read()
    title = text.splitlines()[0].lstrip("# ").strip()
    html = markdown.markdown(text, extensions=["tables"])
    parts.append(f'<section id="s{i}">' + embed(html, os.path.dirname(os.path.join(ROOT, d))) + "</section>")
    toc.append(f'<a href="#s{i}">{title}</a>')
page = f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Digital quad NVG - research report</title><style>{CSS}</style></head><body>' \
       f'<nav><strong>Contents</strong>{"".join(toc)}</nav>' + "".join(parts) + "</body></html>"
open(os.path.join(ROOT, "research_report.html"), "w", encoding="utf-8").write(page)
print("written", round(len(page) / 1e6, 1), "MB")
