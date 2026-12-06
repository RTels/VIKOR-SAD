#!/usr/bin/env bash
# Publish the current commit to a Hugging Face Space (SDK: Docker).
# Usage: deploy/publicar_hf.sh https://huggingface.co/spaces/<user>/<space>
# Needs a Hugging Face access token with write access as the git password.
set -euo pipefail
[ $# -eq 1 ] || { echo "usage: $0 <space git url>"; exit 1; }
raiz="$(git rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
git -C "$raiz" archive HEAD | tar -x -C "$tmp"
cp "$raiz/deploy/huggingface_README.md" "$tmp/README.md"   # Spaces needs the YAML header
rm -rf "$tmp/.github"
cd "$tmp"
git init -q -b main
git add -A
git -c user.name="$(git -C "$raiz" config user.name)" -c user.email="$(git -C "$raiz" config user.email)" \
  commit -q -m "Deploy from RTels/VIKOR-SAD"
git push --force "$1" main
