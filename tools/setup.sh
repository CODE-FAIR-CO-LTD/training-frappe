#!/usr/bin/env bash
# Creates ./.venv (Python 3.13) with the host-side CLI tools pinned in tools/requirements.txt:
# fm (Frappe Manager), bench, ruff and pre-commit. Safe to run again: it re-syncs .venv to the
# lock file, and rebuilds .venv if it was made with another Python version.
#
#   ./tools/setup.sh
#   source .venv/bin/activate      # in every new terminal, then: fm --version
#
# Frappe itself runs on Python 3.14 inside the bench. This venv only holds the commands you type
# on your own machine, and fm needs Python 3.13 (tools/requirements.in explains why).
set -euo pipefail

PY=3.13
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"
LOCK="$ROOT/tools/requirements.txt"

say() { printf '==> %s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die() {
	printf 'ERROR: %s\n' "$*" >&2
	exit 1
}

# fm and bench both shell out to git
command -v git >/dev/null 2>&1 || die "git not found. Install it first (macOS: xcode-select --install, Ubuntu: sudo apt install git)."

# 1. Keep .venv only if it is a virtualenv made with Python 3.13
if [ -e "$VENV" ]; then
	[ -f "$VENV/pyvenv.cfg" ] || die "$VENV exists but is not a virtualenv. Move it away and run again."
	have=$("$VENV/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo broken)
	if [ "$have" != "$PY" ]; then
		say "Rebuilding .venv: it uses Python $have, fm needs $PY"
		rm -rf "$VENV"
	fi
fi

# 2. Create .venv and install exactly what the lock file lists (hashes checked)
if command -v uv >/dev/null 2>&1; then
	[ -d "$VENV" ] || uv venv --quiet --python "$PY" "$VENV" # uv downloads Python 3.13 if missing
	say "Installing tools with uv"
	uv pip sync --quiet --require-hashes --python "$VENV/bin/python" "$LOCK"
elif command -v "python$PY" >/dev/null 2>&1; then
	[ -d "$VENV" ] || "python$PY" -m venv "$VENV"
	say "Installing tools with pip"
	"$VENV/bin/python" -m pip install --quiet --disable-pip-version-check --require-hashes -r "$LOCK"
else
	die "Need uv (recommended) or python$PY. Install uv, open a new terminal, and run this again:
  curl -LsSf https://astral.sh/uv/install.sh | sh"
fi

# 3. Check that every tool starts
say "Installed in .venv:"
for cmd in fm bench ruff pre-commit; do
	out=$("$VENV/bin/$cmd" --version 2>&1) || die "$cmd failed to start:
$out"
	printf '    %-11s %s\n' "$cmd" "$(printf '%s\n' "$out" | tail -n 1 | sed 's/^ *//')"
done

# 4. Things this script does not install: warn only
if ! command -v docker >/dev/null 2>&1; then
	warn "docker not found. fm needs Docker (Docker Desktop on macOS and Windows/WSL2)."
elif ! docker info >/dev/null 2>&1; then
	warn "Docker is installed but not running. Start Docker Desktop before using fm."
fi
node_major=$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)
if [ "$node_major" -lt 24 ]; then
	warn "frontend/ needs Node.js 24 or newer (found: $(node --version 2>/dev/null || echo none)). With nvm: nvm install 24"
fi

cat <<'EOF'

Done. In every new terminal, activate the tools first:
    source .venv/bin/activate
Next step: docs/GETTING_STARTED.md section 3.2 (fm list, then fm create ...).
EOF
