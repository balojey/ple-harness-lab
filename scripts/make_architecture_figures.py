#!/usr/bin/env python3
"""Generate writeup architecture and failure-breakdown SVGs (stdlib only)."""
import csv
import pathlib
import xml.sax.saxutils as sx

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "writeup" / "figures"
OUT.mkdir(parents=True, exist_ok=True)


def esc(s):
    return sx.escape(str(s))


def rect(x, y, w, h, fill="#fff", stroke="#333", rx=8, sw=1.5, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')


def text(x, y, s, size=12, weight="normal", fill="#111", anchor="start"):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}">{esc(s)}</text>')


def arrow(x1, y1, x2, y2, label="", color="#444"):
    parts = [
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
        f'stroke-width="2" marker-end="url(#arrow)"/>'
    ]
    if label:
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 6
        parts.append(text(mx, my, label, 10, fill="#555", anchor="middle"))
    return "".join(parts)


def architecture():
    w, h = 1120, 620
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="sans-serif">',
        '<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="7" refY="3" '
        'orient="auto"><path d="M0,0 L0,6 L7,3 z" fill="#444"/></marker></defs>',
        '<rect width="100%" height="100%" fill="white"/>',
        text(20, 28, "Alexandria: WebSocket harness, task container and model gateway", 18, "bold"),
    ]
    # Evaluator at top
    p.append(rect(410, 46, 300, 54, "#eef3fb", "#3366aa"))
    p.append(text(560, 69, "Evaluator", 14, "bold", anchor="middle"))
    p.append(text(560, 87, "task instruction + deliverables; WebSocket v1", 11, fill="#333", anchor="middle"))
    # Serve container
    p.append(rect(30, 130, 700, 430, "#f7fbf7", "#2e7d32", dash="6 4"))
    p.append(text(48, 153, "Serve container (one per task) — harness-owned logic in green", 14, "bold", "#1b5e20"))
    # Harness box
    p.append(rect(50, 170, 660, 330, "#ffffff", "#2e7d32"))
    p.append(text(66, 193, "serve.py  +  harness.py", 13, "bold", "#1b5e20"))
    p.append(text(66, 212, "Pi coding agent loop (tools, streaming, retries, compaction) + our orchestration", 11, fill="#333"))
    # Pass pipeline boxes
    passes = [
        ("1. INITIAL SOLVE", "read task + criteria; build deliverables early;\nrun calculations in task container"),
        ("2. VERIFY AUDIT ×2", "fresh session each: list every constraint family;\nopen its governing source; check every load case; fix"),
        ("3. INTEGRITY", "files parse; one row per item;\nexact minimum counts; valid register citations"),
        ("4. GEOMETRY", "geometry/set-out rows only:\nremove openings / neglected members; leave design untouched"),
        ("5. ANALYSIS", "reported analysis rows only:\ncheck exact definitions; regenerate from model"),
        ("6. REGISTER", "constraint register only:\nrecall, precision, superseded docs; preserve valid rows"),
    ]
    for i, (title, desc) in enumerate(passes):
        col = i % 2
        row = i // 2
        x = 65 + col * 330
        y = 228 + row * 88
        p.append(rect(x, y, 315, 78, "#eaf5ea", "#2e7d32", rx=6, sw=1))
        p.append(text(x + 10, y + 19, title, 11, "bold", "#1b5e20"))
        for j, line in enumerate(desc.split("\n")):
            p.append(text(x + 10, y + 37 + j * 15, line, 10, fill="#222"))
    # Task tools relay
    p.append(rect(50, 515, 660, 34, "#dff0df", "#2e7d32", rx=5, sw=1))
    p.append(text(66, 536, "task-tools.ts → Relay: exec / read_file / write_file / http (MCP) → task container; "
                           "time guard: STOP_BEFORE_SEC=90s, passes stop below VERIFY_MIN_SEC=1200s", 10, fill="#1b3d1b"))
    # Task container
    p.append(rect(770, 150, 320, 260, "#fff8e8", "#a66a00", dash="6 4"))
    p.append(text(790, 173, "Task container (no internet)", 14, "bold", "#7a4f00"))
    for i, line in enumerate([
        "project files: /filesystem/…, /app/files",
        "deliverables: .xlsx .docx .pdf .ifc .dxf .zip",
        "tools: python3, LibreOffice, CAD/IFC",
        "task MCP servers: Word/Excel/PDF/email/CAD…",
        "MCP relay calls run inside this container",
    ]):
        p.append(text(790, 200 + i * 26, line, 11, fill="#3d2d00"))
    # Model box
    p.append(rect(770, 450, 320, 140, "#f3ecff", "#6a3fb5"))
    p.append(text(790, 475, "Model endpoint: Gemini 4 Neon", 14, "bold", "#4a2180"))
    for i, line in enumerate([
        "native Gemini API / Vertex AI via egress proxy",
        "1,048,576-token context, 65,536 max output",
        "vision enabled (drawings/images forwarded)",
        "highest reasoning level injected by proxy",
        "only outbound destination allowed",
    ]):
        p.append(text(790, 498 + i * 18, line, 10, fill="#2d174f"))
    # arrows
    p.append(arrow(500, 100, 500, 168, "task / done / usage"))
    p.append(arrow(725, 300, 768, 300, "JSON relay"))
    p.append(arrow(725, 250, 768, 250, ""))
    p.append(arrow(725, 360, 768, 380, ""))
    p.append(arrow(250, 500, 780, 480, "model calls via egress proxy"))
    p.append('</svg>')
    (OUT / "architecture.svg").write_text("\n".join(p), encoding="utf-8")


def failures():
    labels = list(csv.DictReader((ROOT / "evidence/data/labels.csv").open()))
    dev = {t["task"]: t.get("domain", "?") for t in
           csv.DictReader(open(ROOT / "evidence/data/tasks.csv"))}
    import yaml
    for t in yaml.safe_load((ROOT / "ple/eval/dev_set.yaml").read_text())["tasks"]:
        dev[t["id"]] = t.get("domain", dev.get(t["id"], "?"))
    order = ["scope_miss", "premature_done", "arithmetic_error", "tool_misuse"]
    short_dom = {
        "Structural engineering": "Structural",
        "Mechanical engineering": "Mechanical",
        "Electrical engineering": "Electrical",
        "Civil engineering": "Civil",
    }
    colors = {"scope_miss": "#4c78a8", "premature_done": "#f58518",
              "arithmetic_error": "#e45756", "tool_misuse": "#54a24b"}
    counts = {d: {k: 0 for k in order} for d in short_dom.values()}
    for r in labels:
        d = short_dom.get(dev.get(r["task"], ""), "Other")
        if d not in counts:
            counts[d] = {k: 0 for k in order}
        if r["label"] in counts[d]:
            counts[d][r["label"]] += 1
    x0, y0, barw = 150, 110, 620
    scale = barw / max(1, max(sum(v.values()) for v in counts.values()))
    w, h = 900, 110 + 70 * len(counts) + 100
    p = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="sans-serif">',
        '<rect width="100%" height="100%" fill="white"/>',
        text(24, 32, "Labelled dev failures by engineering department (49 labels)", 17, "bold"),
        text(24, 54, "Source: evidence/data/labels.csv; label counts by task domain", 11, fill="#555"),
    ]
    for i, d in enumerate(["Structural", "Mechanical", "Electrical", "Civil"]):
        y = y0 + i * 70
        p.append(text(24, y + 27, d, 12, "bold"))
        x = x0
        total = sum(counts[d].values())
        p.append(f'<line x1="{x0}" y1="{y+34}" x2="{x0+barw}" y2="{y+34}" stroke="#ddd"/>')
        for k in order:
            n = counts[d].get(k, 0)
            if not n:
                continue
            wseg = n * scale
            p.append(rect(x, y, wseg, 34, colors[k], colors[k], rx=0, sw=0))
            if wseg > 22:
                p.append(text(x + wseg / 2, y + 22, str(n), 11, "bold", "#fff", "middle"))
            x += wseg
        p.append(text(x + 8, y + 23, f"total {total}", 11, fill="#333"))
    # legend
    ly = y0 + 4 * 70 + 18
    for j, k in enumerate(order):
        lx = 24 + j * 220
        p.append(rect(lx, ly, 14, 14, colors[k], colors[k], rx=2, sw=0))
        p.append(text(lx + 20, ly + 12, k, 11))
    p.append('</svg>')
    (OUT / "failures.svg").write_text("\n".join(p), encoding="utf-8")


if __name__ == "__main__":
    architecture()
    failures()
    print("wrote architecture.svg and failures.svg")
