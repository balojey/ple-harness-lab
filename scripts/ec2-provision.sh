#!/usr/bin/env bash
# Provision a fresh Ubuntu 24.04 EC2 instance as the PLE runner.
#
#   scp scripts/ec2-provision.sh ubuntu@<ip>:~/
#   ssh ubuntu@<ip> 'bash ~/ec2-provision.sh'
#
# Installs Docker Engine (no snap, so none of the local sandbox workarounds
# apply), uv, Harbor 0.20.0, and creates ~/hackathons/kaggle.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
export PATH="$HOME/.local/bin:$PATH"

echo "== apt prerequisites"
sudo apt-get update -qq
sudo apt-get install -y -qq ca-certificates curl gnupg git rsync jq unzip >/dev/null

echo "== docker-ce (official repo)"
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update -qq
sudo apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin >/dev/null
sudo usermod -aG docker ubuntu

echo "== uv + harbor"
if [ ! -x "$HOME/.local/bin/uv" ]; then curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null; fi
uv tool install harbor==0.20.0 --with websockets 2>&1 | tail -1

echo "== layout"
mkdir -p "$HOME/hackathons/kaggle" "$HOME/tmp"

echo "== checks"
docker --version | cut -c1-60
uv --version
"$HOME/.local/bin/harbor" --version 2>&1 | head -1
echo "instance role (IMDS): $(curl -s --max-time 3 http://169.254.169.254/latest/meta-data/iam/security-credentials/ || echo MISSING)"
echo "done; open a new shell (or sg docker) for docker group"
