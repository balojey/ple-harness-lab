# RUNBOOK

Every command we use, in the order we use it. Run from the workspace root
(`/home/hp/hackathons/kaggle`) unless a step says otherwise.

---

## 0. What is missing on this machine right now

`./evidence/ledger.py status` is the live answer. At setup time it reports:

```
❌ docker on PATH    ❌ uv on PATH
⚠  HF_TOKEN          ⚠  MODEL_PROXY_URL
```

Nothing can run the dev set until Docker and uv exist. Both are one-time
installs:

```bash
# uv (user-level, no root)
curl -LsSf https://astral.sh/uv/install.sh | sh
exec $SHELL            # or: source ~/.local/bin/env
                       # ./x already prepends ~/.local/bin, so it works either way

# Docker Engine (needs root; snap or the official repo steps for your distro)
# https://docs.docker.com/engine/install/
docker run --rm hello-world

# if that says `permission denied ... /var/run/docker.sock` (this machine):
sudo groupadd docker                 # snap docker passes --group docker but
                                     # never creates the group, so the socket
                                     # falls back to root:root
sudo usermod -aG docker "$USER"
sudo snap restart docker             # dockerd re-creates the socket in that group
# then open a NEW shell (or `newgrp docker`) and check:
id -nG | grep -qw docker && docker info --format '{{.ServerVersion}}'

# still root:root after the restart (the snap sandbox blocks dockerd's own
# chown)? fix the socket from outside the sandbox, and make it survive restarts:
sudo chgrp docker /run/docker.sock          # immediate, no restart needed
sudo mkdir -p /etc/systemd/system/snap.docker.dockerd.service.d
sudo tee /etc/systemd/system/snap.docker.dockerd.service.d/10-socket-group.conf >/dev/null <<'EOF'
[Service]
ExecStartPost=/bin/sh -c 'for i in $(seq 1 100); do [ -S /run/docker.sock ] && chgrp docker /run/docker.sock && chmod 660 /run/docker.sock && exit 0; sleep 0.1; done; exit 0'
EOF
sudo systemctl daemon-reload
sudo systemctl restart snap.docker.dockerd

# Harbor, pinned to the version the kit expects
uv tool install harbor==0.20.0 --with websockets
```

A system-wide Docker install still needs the socket group. Until `docker info`
succeeds *without* sudo, `./x build`, `./x check` and `./x dev` all fail at the
first Docker call. These work without Docker: `./x validate`, `./x status`,
`./x ingest`, `./x figures`, `./x trace`, `./x wc`, plus reading artifacts by hand.

On this machine (Ubuntu 21.04, docker from snap) two separate sandbox quirks had
to be fixed, in order:

1. **Socket group.** `usermod: group 'docker' does not exist` → socket `root:root`
   even after `usermod` → still `root:root` after a clean `snap restart`, because
   the snap's confinement blocks dockerd's own `chown`. Fixed by the systemd
   drop-in above. `./x` also re-execs through `sg docker` when the current shell
   predates the group, so an already-running terminal (or agent process) does not
   need restarting.
2. **Hidden build context.** `./x build` then failed at the *serve* image with
   `failed to read dockerfile: open Dockerfile: no such file or directory`, while
   the builder image built fine. The snap `home` interface excludes dot-files, so
   the kit's context under `~/.cache/plebench` is invisible to the daemon and it
   receives an empty context. Proven with a control: the same Dockerfile builds
   from `~/snaptest-visible` and fails from `~/.cache/snaptest-hidden`. Fixed by
   pointing the cache at a visible directory — AppArmor checks the resolved path,
   so the symlink is transparent:

   ```bash
   mv ~/.cache/plebench ~/plebench-cache
   ln -s ~/plebench-cache ~/.cache/plebench
   ```

   Anything else that must be bind-mounted or built from (`~/.cache/plebench/tasks`
   included) needs to live outside a dot-directory for the same reason.

Sanity check the wiring:

```bash
python3 --version     # 3.9 is fine for the ledger; the kit runs its own 3.12 via uv
uv --version && docker --version
```

The ledger intentionally uses only the standard library, so it keeps working
whatever Python the kit pulls.

---

### The 8-task baseline after any reboot

```bash
scripts/resume-8.sh
```

Cleans dead containers, starts the proxy, and resumes the 8-task baseline. Tasks
already measured are skipped (recorded in `runs-logs/done-kimi-k3-1.txt`); the
rest are retried. Progress is per task, so a power-off costs at most the task in
flight.

### After a reboot

Power loss kills any run and every container (they come back as `Exited (255)`),
and the model proxy is a plain background process that does not restart itself.
Recovery is four commands, and the build cache means the next run starts at once:

```bash
sg docker -c "docker ps -aq --filter name=plebench | xargs -r docker rm -f"   # dead containers
./x proxy start && ./x proxy test                                             # proxy + tool calls
sg docker -c "docker images | grep plebench-task"                             # task images survive
./x status                                                                    # what is left to fix
```

What survives a reboot: the Docker images (task and serve), the bundle cache
keyed by harness files, `ple/runs/` evidence, and the ledger. What does not: any
run in flight, the containers, and the proxy process.

## 1. Dev-set dataset (once)

The 29 dev tasks live in a **gated** Hugging Face dataset.

1. Sign in and accept the terms, with the same account the token belongs to:
   <https://huggingface.co/datasets/google/physical-engineerings-last-exam>
2. Create a **read** token: <https://huggingface.co/settings/tokens>
   (a fine-grained token needs explicit access to that gated dataset)
3. Put it in `~/ple.env` — outside the workspace, never in the entry:

   ```bash
   cat > ~/ple.env <<'EOF'
   HF_TOKEN=hf_your_read_token_here
   EOF
   chmod 600 ~/ple.env
   ```

`./x` passes `--env-file ~/ple.env` to `kit check`, `task`, `dev` and `regrade`
automatically (`PLE_ENV=<file>` overrides the path), and `./x status` reads it to
report whether the key is present. Nothing reads `HF_TOKEN` from the repo, so a
key there would be useless as well as disqualifying.

`eval/run.py` downloads the latest dataset commit into `~/.cache/plebench/tasks`
and records that commit in `results.json`, so a later `--regrade` uses the same
tasks. On this machine that path is a symlink to `~/plebench-cache` — keep it out
of a dot-directory or snap Docker cannot mount it (RUNBOOK §0).

---

## 2. Local model proxy (once per session)

`google-cloud/*` models are served by a LiteLLM proxy backed by **your** Vertex
AI project for local runs. In evaluation Google supplies the key; locally you pay.

```bash
gcloud auth application-default login
export VERTEXAI_PROJECT=<your-gcp-project>
export MODEL_PROXY_KEY=$(openssl rand -hex 24)
kit/model_proxy/start.sh &            # serves google-cloud models on :4000
export MODEL_PROXY_URL=http://localhost:4000
```

Prefer a file over exports:

```bash
cat > ~/ple.env <<'EOF'
HF_TOKEN=hf_...
VERTEXAI_PROJECT=my-project
MODEL_PROXY_KEY=...
MODEL_PROXY_URL=http://localhost:4000
EOF
# then add --env-file ~/ple.env to kit/eval commands
```

Two gotchas the kit documents, both real:

- The proxy must listen on `0.0.0.0` (not `127.0.0.1`) for verifier containers
  to reach the judge on Linux.
- A `google-cloud` entry's key works only for its declared model at evaluation
  time, but your local proxy serves all eleven. Do not read cross-model success
  locally as proof it works in Stage 2.

---

## 2b. Bedrock model proxy (the dev engine)

`google-cloud/gpt-oss-120b` is served locally by Bedrock through a LiteLLM proxy,
so `submission.yaml` never changes between dev and submission.

```bash
./x proxy start          # :4000, logs in bedrock/proxy.log
./x proxy status
./x proxy test           # tool-call round trip for three models
./x proxy stop
```

`MODEL_PROXY_KEY` and `MODEL_PROXY_URL` live in `~/ple.env`. Credentials come
from the normal AWS chain (`~/.aws`, region `us-east-1`).

Every model the proxy serves, and its cost category:

| Proxy name | Bedrock model | Use |
|---|---|---|
| `gpt-oss-120b` | `openai.gpt-oss-120b-1:0` | **submission model** (kit-accepted, identical weights) |
| `kimi-k3.1` | `us.moonshotai.kimi-k3.1` | strongest available dev model |
| `qwen3-vl-235b` | `qwen.qwen3-vl-235b-a22b` | vision, for drawing-heavy tasks |
| `qwen3-next-80b` | `qwen.qwen3-next-80b-a3b` | 13-roster name match |
| `deepseek-v3.2` | `deepseek.v3.2` | 13-roster name match; default judge |
| `minimax-m2.5`, `nemotron-super-120b`, `devstral-2-123b` | | alternatives |

Denied on this account: GPT-6/6.2, GPT-5.5/5.6, Grok 4.7, GLM 5.4, Llama 4.

**Snap Docker caveat.** Containers started with `--security-opt
no-new-privileges` fail with `exec …: operation not permitted` under the docker
snap. `./x` sets `PLE_DROP_NNP=1` and `scripts/kit-local-patch.sh` makes the kit
honour it. Re-apply the patch after any `git pull` in `ple/`; `--check` reports
whether it is still in place.

## 3. Check the entry

```bash
uv run python -m kit check harness            # builds, serves, smoke + MCP test
uv run python -m kit validate harness         # submission.yaml only, no Docker
uv run python -m kit artifacts harness        # artifacts/ rules only
```

`kit check` ends with `ready to submit` only when the entry is committed, the
artifacts are valid and the model is a `google-cloud/<id>`. Logs land in
`~/.cache/plebench/<name>/`.

Fast iteration when only the harness code changed:

```bash
uv run python -m kit check harness --no-smoke
```

---

## 4. Iterate on one task

```bash
uv run python eval/run.py harness --tasks wind-diaphragm-shear
```

That writes `ple/runs/harness-<timestamp>/` and refreshes only that task's folder
in `harness/artifacts/`. Use a fixed subset of ~8 tasks for the daily loop (one
or two per discipline) and the full set every few experiments.

Judge-graded tasks need a judge endpoint; the proxy is used by default:

```bash
export JUDGE_MODEL=claude-opus-5-5        # optional
# or point at any OpenAI-compatible judge:
export JUDGE_BASE_URL=... JUDGE_API_KEY=...
```

---

## 5. Full dev-set run (the expensive one)

```bash
uv run python eval/run.py harness
./evidence/ledger.py ingest --all
./evidence/ledger.py tag harness-<timestamp> "+short-name-of-the-change"
./evidence/ledger.py note harness-<timestamp> "hypothesis: ..."
./evidence/ledger.py report
```

Then commit harness + artifacts together, in `harness/`:

```bash
git -C harness add -A
git -C harness commit -m "dev run: <what changed>"
git -C harness rev-parse HEAD      # this SHA goes in the writeup
```

Regrade without re-running the harness (judge was down, etc.):

```bash
uv run python eval/run.py --regrade ple/runs/harness-<timestamp>
uv run python eval/run.py --artifacts harness
```

---

## 6. Label failures

Diagnose while the trace is fresh. Traces are in
`ple/runs/<run>/attempt*/jobs/dev/<task>__*/agent/` and in
`harness/artifacts/<task>/trajectory.json`.

```bash
./evidence/ledger.py label wind-diaphragm-shear harness-20261201-101500 \
    code_clause_wrong --note "used ASCE 7-16 §12.10.1 instead of the 7-22 table"
```

Valid labels are the eight in `evidence/taxonomy.json`; the tool refuses anything
else on purpose. `./evidence/ledger.py status` lists what is still unlabelled.

---

## 7. Figures and readiness

```bash
./evidence/ledger.py report     # scoreboard, score-vs-cost, failures, cross-model
./evidence/ledger.py status     # rubric checklist + single next action
```

All four reports regenerate from `evidence/data/*.csv`; nothing is hand-typed.
Fill `evidence/prices.json` before quoting costs — the ledger prints `—` rather
than inventing a number.

---

## 8. Submission checklist

1. `kit check harness` → `ready to submit`
2. Full dev run with the final `model_api`, committed, clean tree
3. `ledger.py status` → no dirty runs, cross-model table filled
4. Writeup: ≤2,000 words, 5 rubric sections, 3 figures, 40-char SHA at the top
5. GitHub: repo public (or PLE-submission app installed), `artifacts/` committed
   as an unpacked folder, no LFS, under 512 MiB / 10,000 files
6. Kaggle → Writeups → New Writeup → attach repo + SHA → Submit

---

## 9. Known failure modes

| Symptom | Cause | Fix |
|---|---|---|
| `Harbor is not installed` | wrong env | `uv tool install harbor==0.20.0 --with websockets` |
| `permission denied ... /var/run/docker.sock` | no socket group (snap) | RUNBOOK §0: create the group, then the systemd drop-in |
| builder image builds, then `failed to read dockerfile: open Dockerfile: no such file or directory` | snap `home` interface excludes dot-directories, so the build context under `~/.cache/plebench` is invisible to the daemon | point `~/.cache/plebench` at a visible directory (below) |
| judge unreachable from verifier | proxy bound to loopback | bind `0.0.0.0`, or use the bridge gateway |
| `ContextWindowExceededError` | harness feeds whole files | add compaction / tool-output truncation; label `budget_exhausted` |
| task scores 0 with `ended: ok` | wrong deliverable path or empty file | read the task's `deliverables` in `eval/dev_set.yaml`; label `premature_done` |
| artifacts rejected | edited by hand, LFS, or `.gitignore`d | regenerate with `eval/run.py`, `git add -f artifacts` |
| score not reproducible | run from a dirty tree | commit first, then run |
