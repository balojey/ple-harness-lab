#!/usr/bin/env python3
"""The PLE evidence ledger: turn dev-set runs into the data the writeup needs.

The writeup is not a story, it is a report over an experiment log. This tool
keeps that log and regenerates the three figures the rubric requires.

  ./evidence/ledger.py ingest --all         # ingest every ple/runs/* directory
  ./evidence/ledger.py ingest ple/runs/x    # ingest one run directory
  ./evidence/ledger.py baseline             # the template's committed artifacts
  ./evidence/ledger.py tag RUN TAG          # name an experiment ("+unit-check")
  ./evidence/ledger.py note RUN "text"      # why you ran it
  ./evidence/ledger.py label TASK RUN LABEL ["--note" ...]
  ./evidence/ledger.py report               # write docs/writeup/figures/*
  ./evidence/ledger.py status               # rubric readiness, next action

Data lives in evidence/data/*.csv (small, versioned). Raw runs stay in ple/runs/.

Design rules: standard library only (runs on the system python, no venv), never
guess a number it did not read, and never compute a cost without a price.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
PLE = ROOT / "ple"
RUNS = PLE / "runs"
HARNESS = ROOT / "harness"
FIGURES = ROOT / "docs" / "writeup" / "figures"

RUN_FIELDS = [
    "run_id", "date", "harness", "model_api", "git_sha", "dirty", "mean_score",
    "n_tasks", "n_measured", "tokens_input", "tokens_cache", "tokens_output",
    "cost_usd", "wall_s", "tag", "note", "source",
]
TASK_FIELDS = [
    "run_id", "task", "domain", "grading", "score", "measured", "status", "kind",
    "seconds", "tokens_input", "tokens_cache", "tokens_output", "cost_usd",
]
LABEL_FIELDS = ["run_id", "task", "label", "group", "note", "date"]

FAIL_SCORE = 0.5  # a task scoring below this is a failure worth labelling


# --------------------------------------------------------------- small utils
def read_json(path: pathlib.Path) -> Dict[str, Any]:
  return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path: pathlib.Path, fields: List[str]) -> List[Dict[str, str]]:
  if not path.is_file():
    return []
  with path.open(newline="", encoding="utf-8") as fh:
    return [{k: row.get(k, "") for k in fields} for row in csv.DictReader(fh)]


def write_csv(path: pathlib.Path, fields: List[str], rows: List[Dict[str, Any]]) -> None:
  """Writes rows sorted by the first field, atomically."""
  path.parent.mkdir(parents=True, exist_ok=True)
  tmp = path.with_suffix(path.suffix + ".tmp")
  with tmp.open("w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=fields)
    writer.writeheader()
    for row in sorted(rows, key=lambda r: tuple(str(r.get(k, "")) for k in fields)):
      writer.writerow({k: "" if row.get(k) is None else row.get(k) for k in fields})
  os.replace(tmp, path)


def num(value: Any) -> Optional[float]:
  if value is None or value == "":
    return None
  try:
    return float(value)
  except (TypeError, ValueError):
    return None


def fmt(value: Any, places: int = 3) -> str:
  f = num(value)
  if f is None:
    return "—"
  return f"{f:.{places}f}"


def money(value: Any) -> str:
  f = num(value)
  return "—" if f is None else f"${f:,.2f}"


def short(sha: str, n: int = 8) -> str:
  return (sha or "—")[:n]


def now() -> str:
  return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def env_value(name: str) -> str:
  """Reads a setting from the environment, then from ~/ple.env (PLE_ENV)."""
  if os.environ.get(name):
    return os.environ[name]
  path = pathlib.Path(os.environ.get("PLE_ENV") or pathlib.Path.home() / "ple.env")
  if not path.is_file():
    return ""
  try:
    for line in path.read_text(encoding="utf-8").splitlines():
      line = line.strip()
      if not line or line.startswith("#") or "=" not in line:
        continue
      key, value = line.split("=", 1)
      if key.strip() == name:
        return value.strip().strip("'\"")
  except OSError:
    return ""
  return ""


# ------------------------------------------------------------- dev-set lookup
def dev_set() -> Dict[str, Dict[str, str]]:
  """Parses task -> {domain, grading} from ple/eval/dev_set.yaml.

  A four-line-per-task YAML file; a regex reader keeps this tool dependency-free.
  """
  path = PLE / "eval" / "dev_set.yaml"
  out: Dict[str, Dict[str, str]] = {}
  current: Optional[str] = None
  if not path.is_file():
    return out
  for line in path.read_text(encoding="utf-8").splitlines():
    m = re.match(r"\s*-\s*id:\s*(\S+)", line)
    if m:
      current = m.group(1)
      out[current] = {}
      continue
    if current is None:
      continue
    for key in ("domain", "grading"):
      m = re.match(rf"\s*{key}:\s*(.+?)\s*$", line)
      if m:
        out[current][key] = m.group(1)
  return out


def prices() -> Tuple[Dict[str, Dict[str, float]], Dict[str, Any]]:
  path = HERE / "prices.json"
  raw = read_json(path) if path.is_file() else {}
  meta = raw.pop("_note", {})
  return raw, meta


def cost_of(model: str, tin: Any, tcache: Any, tout: Any) -> Optional[float]:
  """USD for one task, or None when the model has no price entry."""
  table, _ = prices()
  price = table.get(model) or {}
  if not price or any(price.get(k) is None for k in ("input", "cache", "output")):
    return None
  per_m = {k: float(price[k]) / 1_000_000.0 for k in ("input", "cache", "output")}
  return (
      (num(tin) or 0.0) * per_m["input"]
      + (num(tcache) or 0.0) * per_m["cache"]
      + (num(tout) or 0.0) * per_m["output"]
  )


# ------------------------------------------------------------------- ingest
def run_id_of(run_dir: pathlib.Path) -> str:
  return run_dir.name


def from_results(run_dir: pathlib.Path) -> Optional[Tuple[Dict[str, Any], List[Dict[str, Any]]]]:
  """Builds ledger rows from a `eval/run.py` output directory."""
  results = run_dir / "results.json"
  if not results.is_file():
    return None
  try:
    data = read_json(results)
  except (OSError, ValueError) as exc:
    print(f"skip {run_dir.name}: results.json unreadable ({exc})", file=sys.stderr)
    return None
  tasks_meta = dev_set()
  model = str(data.get("model") or "")
  # Provenance is per run, so read the run's own exported manifest, never the
  # submission's current one (which a later run may have overwritten).
  sha, dirty = "", ""
  manifest = run_dir / "artifacts" / "manifest.json"
  if manifest.is_file():
    try:
      h = read_json(manifest).get("harness") or {}
      sha, dirty = str(h.get("commit") or ""), str(bool(h.get("dirty"))).lower()
    except (OSError, ValueError):
      pass
  run_id = run_id_of(run_dir)
  task_rows: List[Dict[str, Any]] = []
  scores, measured, seconds = [], 0, 0.0
  tin = tcache = tout = 0.0
  cost_total, priced = 0.0, True
  for t in data.get("tasks") or []:
    task = str(t.get("id") or "")
    tok = t.get("tokens") or {}
    row = {
        "run_id": run_id,
        "task": task,
        "domain": tasks_meta.get(task, {}).get("domain", ""),
        "grading": tasks_meta.get(task, {}).get("grading", ""),
        "score": t.get("score"),
        "measured": str(bool(t.get("measured"))).lower(),
        "status": t.get("status") or "",
        "kind": t.get("kind") or "",
        "seconds": t.get("seconds") or "",
        "tokens_input": tok.get("input") or "",
        "tokens_cache": tok.get("cache") or "",
        "tokens_output": tok.get("output") or "",
        "cost_usd": "",
    }
    c = cost_of(model, row["tokens_input"], row["tokens_cache"], row["tokens_output"])
    if c is None:
      priced = False
    else:
      row["cost_usd"] = round(c, 6)
      cost_total += c
    task_rows.append(row)
    scores.append(num(t.get("score")) or 0.0)
    measured += 1 if t.get("measured") else 0
    seconds += num(t.get("seconds")) or 0.0
    tin += num(row["tokens_input"]) or 0.0
    tcache += num(row["tokens_cache"]) or 0.0
    tout += num(row["tokens_output"]) or 0.0
  mean = sum(scores) / len(scores) if scores else 0.0
  run_row = {
      "run_id": run_id,
      "date": data.get("date") or "",
      "harness": data.get("submission") or "",
      "model_api": model,
      "git_sha": sha,
      "dirty": dirty,
      "mean_score": round(mean, 6),
      "n_tasks": len(scores),
      "n_measured": measured,
      "tokens_input": int(tin) if tin else "",
      "tokens_cache": int(tcache) if tcache else "",
      "tokens_output": int(tout) if tout else "",
      "cost_usd": round(cost_total, 6) if priced else "",
      "wall_s": int(seconds) if seconds else "",
      "tag": "",
      "note": "",
      "source": "results.json",
  }
  return run_row, task_rows


def from_manifest(run_id: str = "tpl-baseline") -> Optional[Tuple[Dict[str, Any], List[Dict[str, Any]]]]:
  """Bootstraps a run from a committed `artifacts/manifest.json`.

  The template ships a complete 29-task dev run with per-task rewards but no
  token counts, so this row has scores and no cost. That is the baseline to beat.
  """
  path = HARNESS / "artifacts" / "manifest.json"
  if not path.is_file():
    print(f"no {path}", file=sys.stderr)
    return None
  data = read_json(path)
  h = data.get("harness") or {}
  model = str(h.get("model_api") or "")
  tasks_meta = dev_set()
  task_rows: List[Dict[str, Any]] = []
  for task, entry in (data.get("tasks") or {}).items():
    reward = num(entry.get("reward"))
    task_rows.append({
        "run_id": run_id,
        "task": task,
        "domain": tasks_meta.get(task, {}).get("domain", ""),
        "grading": tasks_meta.get(task, {}).get("grading", ""),
        "score": reward,
        "measured": "true",
        "status": str(entry.get("ended") or ""),
        "kind": "",
        "seconds": "",
        "tokens_input": "",
        "tokens_cache": "",
        "tokens_output": "",
        "cost_usd": "",
    })
  scores = [num(r["score"]) or 0.0 for r in task_rows]
  run_row = {
      "run_id": run_id,
      "date": data.get("created") or "",
      "harness": str(h.get("name") or ""),
      "model_api": model,
      "git_sha": str(h.get("commit") or ""),
      "dirty": str(bool(h.get("dirty"))).lower(),
      "mean_score": round(sum(scores) / len(scores), 6) if scores else 0.0,
      "n_tasks": len(scores),
      "n_measured": len(scores),
      "tokens_input": "", "tokens_cache": "", "tokens_output": "",
      "cost_usd": "",
      "wall_s": "",
      "tag": "baseline",
      "note": "committed template artifacts (no token counts)",
      "source": "manifest.json",
  }
  return run_row, task_rows


def upsert(run_row: Dict[str, Any], task_rows: List[Dict[str, Any]]) -> None:
  runs = {r["run_id"]: r for r in load_csv(DATA / "runs.csv", RUN_FIELDS)}
  tasks = load_csv(DATA / "tasks.csv", TASK_FIELDS)
  prior = runs.get(run_row["run_id"], {})
  # keep human annotations across re-ingests
  for key in ("tag", "note"):
    if prior.get(key) and not run_row.get(key):
      run_row[key] = prior[key]
  runs[run_row["run_id"]] = run_row
  tasks = [t for t in tasks if t["run_id"] != run_row["run_id"]] + task_rows
  write_csv(DATA / "runs.csv", RUN_FIELDS, list(runs.values()))
  write_csv(DATA / "tasks.csv", TASK_FIELDS, tasks)
  print(f"{run_row['run_id']}: {run_row['n_tasks']} tasks, mean {fmt(run_row['mean_score'])}")


def ingest(paths: List[pathlib.Path], all_runs: bool) -> int:
  if all_runs:
    paths = sorted(p for p in RUNS.glob("*") if p.is_dir()) if RUNS.is_dir() else []
    if not paths:
      print(f"no run directories under {RUNS}", file=sys.stderr)
      return 1
  count = 0
  for path in paths:
    got = from_results(path)
    if got is None:
      print(f"skip {path}: no results.json", file=sys.stderr)
      continue
    upsert(*got)
    count += 1
  return 0 if count else 1


# ---------------------------------------------------------------- annotate
def taxonomy() -> Dict[str, Dict[str, str]]:
  return read_json(HERE / "taxonomy.json")["labels"]


def label(task: str, run_id: str, name: str, note: str) -> int:
  labels = taxonomy()
  if name not in labels:
    print(f"not a label: {name!r}\nchoose one of: {', '.join(labels)}", file=sys.stderr)
    return 2
  rows = load_csv(DATA / "labels.csv", LABEL_FIELDS)
  rows = [r for r in rows if not (r["run_id"] == run_id and r["task"] == task)]
  rows.append({
      "run_id": run_id, "task": task, "label": name,
      "group": labels[name].get("group", ""), "note": note, "date": now(),
  })
  write_csv(DATA / "labels.csv", LABEL_FIELDS, rows)
  print(f"{run_id}/{task}: {name}" + (f" — {note}" if note else ""))
  return 0


def annotate_run(run_id: str, field: str, value: str) -> int:
  rows = load_csv(DATA / "runs.csv", RUN_FIELDS)
  found = False
  for row in rows:
    if row["run_id"] == run_id:
      row[field] = value
      found = True
  if not found:
    print(f"no run {run_id!r} in the ledger; ingest it first", file=sys.stderr)
    return 1
  write_csv(DATA / "runs.csv", RUN_FIELDS, rows)
  print(f"{run_id}: {field} = {value!r}")
  return 0


# ------------------------------------------------------------------ reports
def runs_table(rows: List[Dict[str, str]]) -> List[str]:
  head = ("| run | date | model | commit | tag | score | tasks | tokens (in/out) | cost |\n"
          "|---|---|---|---|---|---|---|---|---|")
  out = [head]
  for r in sorted(rows, key=lambda x: num(x["mean_score"]) or -1):
    tokens = f"{r['tokens_input'] or '—'}/{r['tokens_output'] or '—'}" if r["tokens_input"] else "—"
    out.append(
        f"| `{r['run_id']}` | {(r['date'] or '')[5:16]} | {r['model_api'].replace('google-cloud/','')} "
        f"| {short(r['git_sha'])} | {r['tag'] or '—'} | **{fmt(r['mean_score'])}** "
        f"| {r['n_measured']}/{r['n_tasks']} | {tokens} | {money(r['cost_usd'])} |"
    )
  return out


def scoreboard() -> str:
  runs = load_csv(DATA / "runs.csv", RUN_FIELDS)
  if not runs:
    return "# Scoreboard\n\nNo runs ingested yet. Run `./evidence/ledger.py ingest --all`.\n"
  best = max(runs, key=lambda r: num(r["mean_score"]) or 0)
  lines = ["# Scoreboard (generated — do not edit)", ""]
  lines += runs_table(runs)
  lines += [
      "",
      f"Best: **{fmt(best['mean_score'])}** on `{best['run_id']}` ({best['model_api']}, "
      f"commit {short(best['git_sha'])}). Stage 2 needs a mean of at least **0.138** "
      "to reach the prize frontier.",
      "",
  ]
  return "\n".join(lines)


def efficiency() -> str:
  """Score vs compute: the rubric's 'efficiency & scaling' row."""
  runs = [r for r in load_csv(DATA / "runs.csv", RUN_FIELDS) if r["n_tasks"]]
  priced = [r for r in runs if num(r["cost_usd"]) is not None]
  tokened = [r for r in runs if num(r["tokens_input"]) is not None]
  lines = ["# Efficiency & scaling (generated — do not edit)", ""]
  axis, series = ("cost_usd", priced) if len(priced) >= 2 else ("tokens", tokened)
  if len(series) < 2:
    lines += [
        "Not enough runs with a compute measurement to plot a curve. "
        "Two things are missing:",
        "",
        "1. At least two dev-set runs on the **same task set** that differ in budget.",
        "2. Filled prices in `evidence/prices.json` (needed for the cost axis).",
        "",
        "Until then use total tokens (input + output) as the budget axis — the "
        "rubric accepts calls, tokens, runtime, or verification attempts.",
        "",
    ]
    return "\n".join(lines)
  if axis == "cost_usd":
    value = lambda r: num(r["cost_usd"]) or 0.0  # noqa: E731
    xlabel = "cost (USD)"
  else:
    value = lambda r: (num(r["tokens_input"]) or 0) + (num(r["tokens_output"]) or 0)  # noqa: E731
    xlabel = "tokens (input + output)"
  ordered = sorted(series, key=value)
  best = max(series, key=lambda r: num(r["mean_score"]) or 0)
  top = num(best["mean_score"]) or 0.0
  near = [r for r in series if (num(r["mean_score"]) or 0) >= top - 0.02]
  cheapest = min(near, key=value)
  lines += [
      f"Axis: **{xlabel}**. Mark on the final figure where accuracy plateaus.",
      "",
      f"| run | {xlabel} | mean score | tag |",
      "|---|---|---|---|",
  ]
  for r in ordered:
    x = f"${value(r):,.2f}" if axis == "cost_usd" else f"{int(value(r)):,}"
    lines.append(f"| `{r['run_id']}` | {x} | {fmt(r['mean_score'])} | {r['tag'] or '—'} |")
  lines += [
      "",
      f"- Plateau: **{fmt(top)}**, first reached by `{cheapest['run_id']}` at "
      f"{('$%.2f' % value(cheapest)) if axis == 'cost_usd' else f'{int(value(cheapest)):,} tokens'}.",
      f"- Headroom: **{1.0 - top:.3f}** of the 1.0 scale is still unclaimed.",
      "- Every run above the plateau is paying for nothing; every run left of it "
      "is leaving score on the table. A harness improvement should move the whole "
      "curve, not one point.",
      "",
  ]
  svg = scatter(ordered, value, xlabel, axis)
  if svg:
    FIGURES.mkdir(parents=True, exist_ok=True)
    (FIGURES / "score-vs-cost.svg").write_text(svg, encoding="utf-8")
    lines += ["Figure: `docs/writeup/figures/score-vs-cost.svg` "
              "(regenerate with `./x figures`; polish from `data/*.csv` if needed).", ""]
  return "\n".join(lines)


def scatter(rows: List[Dict[str, str]], value, xlabel: str, axis: str) -> str:
  """Clean SVG scatter: log budget axis, model colours, collision-free callouts."""
  models = {
      "openai-compatible/kimi-k3.1": ("Kimi K3.1", "#1f77b4"),
      "openai-compatible/deepseek-v3.2": ("DeepSeek V3.2", "#d62728"),
      "openai-compatible/nova-2-lite": ("Nova 2 Lite", "#2ca02c"),
  }
  rows = [r for r in rows if r["model_api"] in models and value(r) > 0]
  if len(rows) < 2 or len({value(r) for r in rows}) < 2:
    return ""
  w, h = 960, 600
  left, right, top, bottom = 78, 36, 72, 68
  pw, ph = w - left - right, h - top - bottom
  xs = [value(r) for r in rows]
  logx = axis == "tokens"
  if logx:
    import math
    lo, hi = min(xs), max(xs)
    lo, hi = math.log10(lo), math.log10(hi)
    if lo == hi:
      lo, hi = lo - 0.5, hi + 0.5
    def px(x): return left + (math.log10(x) - lo) / (hi - lo) * pw
    xticks = []
    for e in range(int(math.ceil(lo)), int(math.floor(hi)) + 1):
      xticks.append((10 ** e, e))
  else:
    lo, hi = min(xs), max(xs)
    if lo == hi:
      hi = lo + 1
    def px(x): return left + (x - lo) / (hi - lo) * pw
    xticks = [(lo + (hi - lo) * k / 5, None) for k in range(6)]
  def py(y): return top + ph - max(0.0, min(1.0, y)) * ph
  parts = [
      f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
      f'viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="12">',
      f'<rect width="{w}" height="{h}" fill="white"/>',
      f'<text x="{left}" y="28" font-size="17" font-weight="bold" fill="#111">'
      'Score vs compute budget (logged dev runs)</text>',
      f'<text x="{left}" y="47" font-size="11" fill="#555">'
      'Colours = model; dots hoverable with run id; selected runs annotated</text>',
  ]
  # horizontal grid + y ticks
  for tick in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
    y = py(tick)
    parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w-right}" y2="{y:.1f}" stroke="#e8e8e8"/>')
    parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" fill="#555">{tick:.1f}</text>')
  # vertical grid + x ticks
  for xv, exp in xticks:
    x = px(xv)
    parts.append(f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{h-bottom}" stroke="#f0f0f0"/>')
    if logx:
      names = {4: "10k", 5: "100k", 6: "1M", 7: "10M", 8: "100M", 9: "1B", 10: "10B"}
      lab = names.get(exp, f"1e{exp}")
    else:
      lab = f"${xv:,.0f}"
    parts.append(f'<text x="{x:.1f}" y="{h-bottom+18}" text-anchor="middle" fill="#555">{lab}</text>')
  # axes
  parts += [
      f'<line x1="{left}" y1="{h-bottom}" x2="{w-right}" y2="{h-bottom}" stroke="#444"/>',
      f'<line x1="{left}" y1="{top}" x2="{left}" y2="{h-bottom}" stroke="#444"/>',
      f'<text x="{left+pw/2:.1f}" y="{h-20}" text-anchor="middle" fill="#333">'
      f'{xlabel}{" (log scale)" if logx else ""}</text>',
      f'<text x="22" y="{top+ph/2:.1f}" text-anchor="middle" fill="#333" '
      f'transform="rotate(-90 22 {top+ph/2:.1f})">dev-set mean score</text>',
  ]
  # model legend (top right inside plot)
  lx = w - right - 170
  for i, (mid, (name, colour)) in enumerate(models.items()):
    yy = 20 + i * 17
    parts.append(f'<circle cx="{lx}" cy="{yy-4}" r="5" fill="{colour}"/>')
    parts.append(f'<text x="{lx+10}" y="{yy}" fill="#333" font-size="11">{name}</text>')
  # points with hover title
  for r in rows:
    x, y = px(value(r)), py(num(r["mean_score"]) or 0.0)
    _, colour = models[r["model_api"]]
    xv = f"{int(value(r)):,}" if logx else f"${value(r):.2f}"
    parts.append(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{colour}" opacity="0.72" stroke="white" stroke-width="0.8">'
        f'<title>{r["run_id"]} | {(r["tag"] or "—")} | score {fmt(r["mean_score"])} | {xv}</title></circle>'
    )
  # choose key points to annotate (dedupe by run id)
  def best_of(rs):
    return max(rs, key=lambda r: (num(r["mean_score"]) or 0, -value(r))) if rs else None
  picks = []
  for mid in models:
    b = best_of([r for r in rows if r["model_api"] == mid])
    if b:
      picks.append((b, f"best {models[mid][0]}: {fmt(b['mean_score'])}"))
  best_overall = best_of(rows)
  if best_overall:
    picks.append((best_overall, f"best overall: {fmt(best_overall['mean_score'])}"))
  scored = [r for r in rows if (num(r["mean_score"]) or 0) > 0]
  if scored:
    cheap = min(scored, key=value)
    picks.append((cheap, f"cheapest >0: {fmt(cheap['mean_score'])}"))
  big = max(rows, key=value)
  picks.append((big, f"largest budget: {fmt(big['mean_score'])}"))
  # dedupe, keep order
  seen = set(); callouts = []
  for r, text in picks:
    if r["run_id"] in seen:
      continue
    seen.add(r["run_id"])
    tag = (r["tag"] or r["run_id"].replace("alexandria-", "").replace("kimi-k3-1-", ""))
    callouts.append((r, f"{tag} ({text})"))
  placed = []
  # reserved legend box
  placed.append((lx - 8, 8, lx + 170, 70))
  for r, label in callouts[:8]:
    x, y = px(value(r)), py(num(r["mean_score"]) or 0.0)
    tw, th = max(120, min(250, len(label) * 6.4)), 18
    candidates = [
        (x + 10, y - 28),
        (x + 10, y + 14),
        (x - tw - 10, y - 28),
        (x - tw - 10, y + 14),
    ]
    chosen = None
    for bx, by in candidates:
      bx = max(left + 4, min(w - right - tw - 4, bx))
      by = max(top + 4, min(h - bottom - th - 4, by))
      box = (bx - 2, by - 2, bx + tw + 2, by + th + 2)
      if any(not (box[2] < p[0] or box[0] > p[2] or box[3] < p[1] or box[1] > p[3]) for p in placed):
        continue
      chosen = (bx, by, box)
      break
    if not chosen:
      continue
    bx, by, box = chosen
    placed.append(box)
    parts.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{bx:.1f}" y2="{by+th-4:.1f}" stroke="#999" stroke-width="0.8"/>')
    parts.append(f'<rect x="{bx-2:.1f}" y="{by-2:.1f}" width="{tw+4:.1f}" height="{th:.1f}" fill="white" opacity="0.88" stroke="#ddd" rx="3"/>')
    parts.append(f'<text x="{bx+2:.1f}" y="{by+12:.1f}" font-size="11" fill="#222">{label}</text>')
  parts.append('</svg>')
  return "\n".join(parts)

def failures() -> str:
  """Failure breakdown: the rubric's 'insight & failure analysis' row."""
  runs = {r["run_id"]: r for r in load_csv(DATA / "runs.csv", RUN_FIELDS)}
  tasks = load_csv(DATA / "tasks.csv", TASK_FIELDS)
  labels = load_csv(DATA / "labels.csv", LABEL_FIELDS)
  tax = taxonomy()
  if not tasks:
    return "# Failure breakdown\n\nNo task rows yet. Run `ingest` first.\n"
  labelled = {(l["run_id"], l["task"]): l for l in labels}
  # analyse the newest complete run per model unless a tag says otherwise
  focus = sorted(runs.values(), key=lambda r: (r["date"] or ""), reverse=True)
  focus = [focus[0]] if focus else []
  lines = ["# Failure breakdown (generated — do not edit)", ""]
  if focus:
    run = focus[0]
    rows = [t for t in tasks if t["run_id"] == run["run_id"]]
    failed = [t for t in rows if (num(t["score"]) or 0) < FAIL_SCORE]
    unlabelled = [t for t in failed if (t["run_id"], t["task"]) not in labelled]
    lines += [
        f"Focus run: `{run['run_id']}` ({run['model_api']}, mean "
        f"{fmt(run['mean_score'])}), {len(failed)} of {len(rows)} tasks below "
        f"{FAIL_SCORE}.",
        "",
    ]
    # by label and by group
    counts: Dict[str, int] = {}
    for t in failed:
      l = labelled.get((t["run_id"], t["task"]))
      if l:
        counts[l["label"]] = counts.get(l["label"], 0) + 1
    if counts:
      lines += ["| label | group | what it means | count |", "|---|---|---|---|"]
      for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        meta = tax.get(name, {})
        lines.append(f"| `{name}` | {meta.get('group','')} | {meta.get('means','')} | {n} |")
      groups: Dict[str, int] = {}
      for name, n in counts.items():
        g = tax.get(name, {}).get("group", "?")
        groups[g] = groups.get(g, 0) + n
      lines += ["", "By group: " + ", ".join(
          f"**{g}** {n}" for g, n in sorted(groups.items(), key=lambda kv: -kv[1])) + "."]
      labelled_n = sum(counts.values())
      lines += ["", f"Labelled {labelled_n} of {len(failed)} failures "
                    f"({100.0 * labelled_n / max(1, len(failed)):.0f}%)."]
    else:
      lines += ["No failure labels on this run yet.", ""]
    if unlabelled:
      lines += ["", "Unlabelled failures (label these before the writeup):", "",
                "| task | domain | score |", "|---|---|---|"]
      for t in sorted(unlabelled, key=lambda x: num(x["score"]) or 0):
        lines.append(f"| `{t['task']}` | {t['domain'] or '—'} | {fmt(t['score'])} |")
      lines.append("")
  # by domain across the focus run
  if focus:
    lines += ["", "## By domain", "", "| domain | mean | tasks |", "|---|---|---|"]
    rows = [t for t in tasks if t["run_id"] == focus[0]["run_id"]]
    by_domain: Dict[str, List[float]] = {}
    for t in rows:
      by_domain.setdefault(t["domain"] or "unknown", []).append(num(t["score"]) or 0.0)
    for domain, vals in sorted(by_domain.items(), key=lambda kv: sum(kv[1]) / len(kv[1])):
      lines.append(f"| {domain} | {fmt(sum(vals)/len(vals))} | {len(vals)} |")
    lines.append("")
  return "\n".join(lines)


def cross_model() -> str:
  """Per-model comparison: the rubric's 'cross-model generalizability' row."""
  runs = load_csv(DATA / "runs.csv", RUN_FIELDS)
  tasks = load_csv(DATA / "tasks.csv", TASK_FIELDS)
  by_model: Dict[str, List[Dict[str, str]]] = {}
  for r in runs:
    # only runs we executed ourselves: the bootstrapped baseline used a different
    # judge, so comparing it row-by-row would mix two rulers
    if r["source"] == "results.json" and (num(r["n_measured"]) or 0) >= 1:
      by_model.setdefault(r["model_api"], []).append(r)
  lines = ["# Cross-model comparison (generated — do not edit)", ""]
  if len(by_model) < 2:
    lines += [
        "Only one model has a measured dev-set run so far. Rubric criterion 3 "
        "(15 points) wants the 29 dev tasks on **at least two models, ideally "
        "across families**.",
        "",
        "Cheapest way to get there: keep the harness fixed and change `model_api` "
        "in `submission.yaml`, then run the dev set again. Same commit, other model.",
        "",
    ]
    if by_model:
      lines.append(f"Models present: {', '.join(by_model)}.")
    return "\n".join(lines)
  # newest run per model
  latest = {m: max(rs, key=lambda r: r["date"] or "") for m, rs in by_model.items()}
  model_names = sorted(latest)
  per_task: Dict[str, Dict[str, float]] = {}
  for model in model_names:
    for t in tasks:
      if t["run_id"] == latest[model]["run_id"]:
        per_task.setdefault(t["task"], {})[model] = num(t["score"]) or 0.0
  header = "| task | " + " | ".join(m.replace("google-cloud/", "") for m in model_names) + " | spread |"
  lines += [header, "|" + "---|" * (len(model_names) + 2)]
  for task in sorted(per_task):
    cells = []
    for model in model_names:
      cells.append(fmt(per_task[task].get(model), 2))
    vals = [v for v in per_task[task].values()]
    spread = max(vals) - min(vals) if len(vals) > 1 else 0.0
    lines.append(f"| `{task}` | " + " | ".join(cells) + f" | {spread:.2f} |")
  lines += ["", "| model | mean | tokens in/out | cost |", "|---|---|---|---|"]
  for model in model_names:
    r = latest[model]
    lines.append(f"| {model.replace('google-cloud/','')} | **{fmt(r['mean_score'])}** "
                 f"| {r['tokens_input'] or '—'}/{r['tokens_output'] or '—'} | {money(r['cost_usd'])} |")
  lines += ["", "Read the `spread` column: tasks where one model wins big are the "
                "ones your harness is not making model-independent. Tasks both "
                "score 0 on are harness problems, not model problems.", ""]
  sizes = {m: int(num(latest[m]["n_measured"]) or 0) for m in model_names}
  if len(set(sizes.values())) > 1:
    lines += [f"Note: the runs compared different task counts "
              f"({', '.join(f'{m.split(chr(47))[-1]}: {n}' for m, n in sizes.items())}); "
              "a task missing from one model shows as —.", ""]
  return "\n".join(lines)


def write_reports() -> int:
  FIGURES.mkdir(parents=True, exist_ok=True)
  (FIGURES / "scoreboard.md").write_text(scoreboard(), encoding="utf-8")
  (FIGURES / "score-vs-cost.md").write_text(efficiency(), encoding="utf-8")
  (FIGURES / "failures.md").write_text(failures(), encoding="utf-8")
  (FIGURES / "cross-model.md").write_text(cross_model(), encoding="utf-8")
  print(f"wrote {FIGURES}/{{scoreboard,score-vs-cost,failures,cross-model}}.md")
  return 0


# ------------------------------------------------------------------- status
def status() -> int:
  runs = load_csv(DATA / "runs.csv", RUN_FIELDS)
  tasks = load_csv(DATA / "tasks.csv", TASK_FIELDS)
  labels = load_csv(DATA / "labels.csv", LABEL_FIELDS)
  tax, price = taxonomy(), prices()[0]
  checks: List[Tuple[str, str, str]] = []  # (mark, item, action)

  def add(ok: bool, item: str, action: str, warn: bool = False) -> None:
    # satisfied → ✅; missing but optional → ⚠; missing and required → ❌
    checks.append(("✅" if ok else ("⚠" if warn else "❌"), item, action))

  docker_bin = shutil.which("docker") is not None
  docker = False
  if docker_bin:
    try:
      docker = subprocess.run(["docker", "info"], capture_output=True,
                              timeout=20, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
      docker = False
  uv = shutil.which("uv") is not None
  if docker:
    add(True, "docker usable (daemon reachable)", "")
  elif docker_bin:
    add(False, "docker installed but not usable (socket group)",
        "sudo chgrp docker /run/docker.sock — docs/RUNBOOK.md §0 has the durable fix")
  else:
    add(False, "docker on PATH (required by kit check and eval/run.py)",
        "install Docker Engine; nothing can run the dev set without it")
  add(uv, "uv on PATH (required by the kit)",
      "curl -LsSf https://astral.sh/uv/install.sh | sh")
  add(bool(env_value("HF_TOKEN")), "HF_TOKEN set (gated dev-set dataset)",
      "accept the dataset terms on Hugging Face, then add HF_TOKEN to ~/ple.env", warn=True)
  add(bool(env_value("MODEL_PROXY_URL")), "MODEL_PROXY_URL set (local model proxy)",
      "gcloud auth application-default login && kit/model_proxy/start.sh", warn=True)

  add(bool(tasks), "ledger has task rows", "run ./evidence/ledger.py ingest --all")
  models = {r["model_api"] for r in runs if r["source"] == "results.json"
            and (num(r["n_tasks"]) or 0) >= 20}
  add(len(models) >= 2, f"cross-model coverage ({len(models)} model(s) with our own dev runs)",
      "re-run the dev set with a second model_api, same commit (criterion 3)")

  ablations = [r for r in runs if r["tag"] and r["tag"] != "baseline"]
  add(bool(ablations), f"ablation runs tagged ({len(ablations)})",
      "run an experiment, then: ./evidence/ledger.py tag RUN '+change-name'")

  focus = max(runs, key=lambda r: r["date"] or "", default=None)
  unlabelled = []
  if focus:
    have = {(l["run_id"], l["task"]) for l in labels}
    unlabelled = [t for t in tasks if t["run_id"] == focus["run_id"]
                  and (num(t["score"]) or 0) < FAIL_SCORE
                  and (t["run_id"], t["task"]) not in have]
  add(not unlabelled, f"failures labelled ({len(unlabelled)} unlabelled on newest run)",
      "label each with ./evidence/ledger.py label TASK RUN LABEL")

  filled = sum(1 for m, p in price.items() if isinstance(p, dict)
               and all(p.get(k) is not None for k in ("input", "cache", "output")))
  add(filled >= 2, f"model prices filled ({filled} of 11)",
      "fill evidence/prices.json from cloud.google.com/model-garden/pricing", warn=True)

  dirty = [r["run_id"] for r in runs if r["dirty"] == "true"]
  add(not dirty, f"no run from a dirty tree ({len(dirty)} dirty)",
      "commit before running: the writeup must cite clean commit SHAs")

  writeup = ROOT / "docs" / "writeup" / "WRITEUP.md"
  words = 0
  if writeup.is_file():
    text = writeup.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"^#.*$", " ", text, flags=re.M)
    words = len(text.split())
  add(300 <= words <= 2000, f"writeup drafted ({words} words, limit 2000)",
      "draft sections in docs/writeup/WRITEUP.md; the figures fill themselves in")

  print("\nrubric readiness")
  print("=" * 78)
  for mark, item, action in checks:
    print(f"{mark}  {item}")
    if mark != "✅":
      print(f"    → {action}")
  ready = all(m == "✅" for m, _, _ in checks)
  print("=" * 78)
  print("ready to write the final submission" if ready else
        "not ready: fix the ❌ lines top to bottom; ⚠ lines are judgement calls")
  return 0 if ready else 1


def trace(run_id: str, task: str) -> int:
  """Prints where a task's trajectory lives: for writing the reasoning section."""
  run_dir = RUNS / run_id
  if not run_dir.is_dir():
    print(f"no run directory {run_dir}", file=sys.stderr)
    return 1
  trials = sorted(run_dir.glob(f"attempt*/jobs/dev/{task}__*"))
  print(f"task:  {task}")
  print(f"run:   {run_id}")
  print(f"final: {HARNESS / 'artifacts' / task / 'final_message.md'}")
  print(f"traj:  {HARNESS / 'artifacts' / task / 'trajectory.json'}")
  if not trials:
    print(f"\nno trial directory under {run_dir}/attempt*/jobs/dev/ — was the "
          "task run in this run?")
    return 1
  print("\ntrials:")
  for t in trials:
    print(f"  {t}")
    for sub in ("agent", "verifier"):
      d = t / sub
      if d.is_dir():
        files = sorted(p.name for p in d.iterdir() if p.is_file())[:8]
        print(f"    {sub}/: {', '.join(files)}")
  return 0


# --------------------------------------------------------------------- main
def main(argv: Optional[List[str]] = None) -> int:
  ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
  sub = ap.add_subparsers(dest="cmd", required=True)

  p = sub.add_parser("ingest", help="read ple/runs/*/results.json into the ledger")
  p.add_argument("runs", nargs="*", type=pathlib.Path)
  p.add_argument("--all", action="store_true", help=f"every run under {RUNS}")

  sub.add_parser("baseline", help="import the template's committed artifacts as a run")

  p = sub.add_parser("tag", help="name an experiment on a run")
  p.add_argument("run_id")
  p.add_argument("tag")

  p = sub.add_parser("note", help="say why a run exists")
  p.add_argument("run_id")
  p.add_argument("text")

  p = sub.add_parser("label", help="tag a failed task with a taxonomy label")
  p.add_argument("task")
  p.add_argument("run_id")
  p.add_argument("label")
  p.add_argument("--note", default="")

  p = sub.add_parser("trace", help="show where a task's trajectory and final message live")
  p.add_argument("task")
  p.add_argument("run_id")

  p = sub.add_parser("report", help="write docs/writeup/figures/*")
  p.add_argument("--out", help=argparse.SUPPRESS)

  sub.add_parser("status", help="rubric readiness checklist")

  args = ap.parse_args(argv)
  if args.cmd == "ingest":
    if args.all:
      return ingest([], True)
    if not args.runs:
      return ingest([], True)
    return ingest([path.resolve() for path in args.runs], False)
  if args.cmd == "baseline":
    got = from_manifest()
    if got is None:
      return 1
    upsert(*got)
    return 0
  if args.cmd == "tag":
    return annotate_run(args.run_id, "tag", args.tag)
  if args.cmd == "note":
    return annotate_run(args.run_id, "note", args.text)
  if args.cmd == "label":
    return label(args.task, args.run_id, args.label, args.note)
  if args.cmd == "trace":
    return trace(run_id=args.run_id, task=args.task)
  if args.cmd == "report":
    return write_reports()
  if args.cmd == "status":
    return status()
  return 2


if __name__ == "__main__":
  sys.exit(main())
