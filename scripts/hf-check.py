#!/usr/bin/env python3
"""Does the HF token actually read the gated dev-set files?

`repo_info` and `list_repo_files` succeed for a gated repo even when the account
has not been granted access, so they cannot tell you whether a run will work.
This downloads one real file, which is the only honest test.

  scripts/hf-check.py
"""

import os
import pathlib
import sys
import tempfile

REPO = "google/physical-engineerings-last-exam"
PROBE = "tasks/wind-diaphragm-shear/task.toml"


def env_value(name: str) -> str:
  if os.environ.get(name):
    return os.environ[name]
  path = pathlib.Path(os.environ.get("PLE_ENV") or pathlib.Path.home() / "ple.env")
  if not path.is_file():
    return ""
  for line in path.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
      key, value = line.split("=", 1)
      if key.strip() == name:
        return value.strip().strip("'\"")
  return ""


def main() -> int:
  token = env_value("HF_TOKEN")
  if not token:
    print("HF_TOKEN is missing from the environment and ~/ple.env", file=sys.stderr)
    return 2
  try:
    from huggingface_hub import HfApi, snapshot_download
  except ImportError:
    print("huggingface_hub is not installed: run `uv run` from ple/", file=sys.stderr)
    return 2

  api = HfApi()
  try:
    who = api.whoami(token=token)
    print(f"token account: {who.get('name')} ({who.get('type')})")
  except Exception as exc:  # noqa: BLE001 - the message is the point
    print(f"token rejected by Hugging Face: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 1

  with tempfile.TemporaryDirectory(prefix="hf-probe-") as tmp:
    try:
      snapshot_download(
          REPO, repo_type="dataset", token=token,
          allow_patterns=[PROBE], local_dir=tmp,
      )
    except Exception as exc:  # noqa: BLE001
      name = type(exc).__name__
      print(f"cannot download {PROBE}: {name}")
      if "Gated" in name or "403" in str(exc):
        print(
            "\nThe account can see the repo but has not accepted its terms.\n"
            f"  1. sign in to Hugging Face as '{who.get('name')}'\n"
            f"  2. open https://huggingface.co/datasets/{REPO}\n"
            "  3. click the access/terms button (gating is automatic, so it grants at once)\n"
            "  4. rerun: ./x hf\n"
            "\nNote: repo_info and file listings succeed without access, which is why a\n"
            "token can look healthy and still fail the run."
        )
      else:
        print(f"  {str(exc)[:300]}")
      return 1
  print("gated dataset readable: the dev set will download")
  return 0


if __name__ == "__main__":
  sys.exit(main())
