#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_BIN="${PYTHON:-}"

if [[ -z "$PYTHON_BIN" ]]; then
  for candidate in "$ROOT_DIR/.venv/bin/python" "$ROOT_DIR/backend/venv/bin/python"; do
    if [[ -x "$candidate" ]]; then
      PYTHON_BIN="$candidate"
      break
    fi
  done
fi

if [[ -z "$PYTHON_BIN" ]]; then
  printf 'Python environment not found. Create one with: python3 -m venv .venv\n' >&2
  printf 'Then install backend/requirements.txt into it.\n' >&2
  exit 1
fi

# Find Node: current PATH, then Homebrew/installer locations, then nvm.
if ! command -v node >/dev/null 2>&1; then
  for dir in /usr/local/bin /opt/homebrew/bin; do
    if [[ -x "$dir/node" ]]; then
      export PATH="$dir:$PATH"
      break
    fi
  done
fi
if ! command -v node >/dev/null 2>&1 && [[ -d "$HOME/.nvm/versions/node" ]]; then
  NVM_NODE="$(ls -d "$HOME"/.nvm/versions/node/v* 2>/dev/null | sort -V | tail -1)"
  [[ -n "$NVM_NODE" ]] && export PATH="$NVM_NODE/bin:$PATH"
fi
if ! command -v node >/dev/null 2>&1; then
  printf 'Node.js not found. Install Node 18+ (https://nodejs.org) and retry.\n' >&2
  exit 1
fi

port_busy() { lsof -nP -iTCP:"$1" -sTCP:LISTEN >/dev/null 2>&1; }
for port in 8000 3000; do
  if port_busy "$port"; then
    printf 'Port %s is already in use. Stop the program using it and retry.\n' "$port" >&2
    exit 1
  fi
done

if [[ ! -x "$ROOT_DIR/frontend/node_modules/.bin/next" ]]; then
  printf 'Frontend dependencies not found. Run: cd frontend && npm install\n' >&2
  exit 1
fi

cleanup() {
  if [[ -n "${BACKEND_PID:-}" ]]; then
    kill "$BACKEND_PID" 2>/dev/null || true
    wait "$BACKEND_PID" 2>/dev/null || true
  fi
  if [[ -n "${FRONTEND_PID:-}" ]]; then
    kill "$FRONTEND_PID" 2>/dev/null || true
    wait "$FRONTEND_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

(
  cd "$ROOT_DIR/backend"
  exec "$PYTHON_BIN" -m uvicorn app:app --reload --host 0.0.0.0 --port 8000
) &
BACKEND_PID=$!

(
  cd "$ROOT_DIR/frontend"
  exec npm run dev
) &
FRONTEND_PID=$!

printf 'Frontend:   http://localhost:3000\n'
printf 'Backend:    http://localhost:8000\n'
printf 'API docs:   http://localhost:8000/docs\n'
printf 'Health:     http://localhost:8000/health\n'
printf 'Press Ctrl+C to stop both servers.\n'

wait