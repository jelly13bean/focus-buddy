#!/bin/bash
# ──────────────────────────────────────────────────────────
#  Focus Guardian — One-command startup
#  Usage: bash start.sh [--demo]
#
#  --demo   Also starts the demo replay session so the
#           dashboard populates even without a real monitor.
# ──────────────────────────────────────────────────────────
set -e

ROOT="$(cd "$(dirname "$0")" && pwd)"
VENV="$ROOT/.venv"
BACKEND="$ROOT/backend"
SCRIPTS="$ROOT/scripts"
DEMO=0

# Parse flags
for arg in "$@"; do
  case $arg in --demo) DEMO=1 ;; esac
done

# ── Colours ───────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; CYAN='\033[0;36m'
BOLD='\033[1m'; RESET='\033[0m'

echo ""
echo -e "${BOLD}${CYAN}  ╔══════════════════════════════════════╗${RESET}"
echo -e "${BOLD}${CYAN}  ║   Focus Guardian  🛡️  Startup         ║${RESET}"
echo -e "${BOLD}${CYAN}  ╚══════════════════════════════════════╝${RESET}"
echo ""

# ── 1. Venv check ─────────────────────────────────────────
if [ ! -f "$VENV/bin/activate" ]; then
  echo -e "${RED}✗  No .venv found. Run: python -m venv .venv && pip install -r requirements.txt${RESET}"
  exit 1
fi
source "$VENV/bin/activate"
echo -e "${GREEN}✓  Virtual environment activated${RESET}"

# ── 2. Tesseract check ────────────────────────────────────
if ! command -v tesseract &>/dev/null; then
  echo -e "${RED}✗  tesseract not found. Install: sudo apt install tesseract-ocr${RESET}"
  exit 1
fi
echo -e "${GREEN}✓  Tesseract OCR found ($(tesseract --version 2>&1 | head -1))${RESET}"

# ── 3. Migrate & seed ─────────────────────────────────────
echo ""
echo -e "${CYAN}→  Running migrations …${RESET}"
python "$BACKEND/manage.py" migrate --run-syncdb --verbosity 0
python "$BACKEND/manage.py" seed_focus_guardian --verbosity 0 2>/dev/null || true
echo -e "${GREEN}✓  Database ready${RESET}"

# ── 4. Start Django backend ───────────────────────────────
echo ""
echo -e "${CYAN}→  Starting Django backend on http://127.0.0.1:8000/ …${RESET}"
python "$BACKEND/manage.py" runserver 8000 --verbosity 0 &
DJANGO_PID=$!
sleep 2

if kill -0 "$DJANGO_PID" 2>/dev/null; then
  echo -e "${GREEN}✓  Backend running (PID $DJANGO_PID)${RESET}"
else
  echo -e "${RED}✗  Backend failed to start${RESET}"; exit 1
fi

# ── 5. Start monitor agent ────────────────────────────────
echo ""
echo -e "${CYAN}→  Starting monitor agent (8s interval) …${RESET}"
python "$SCRIPTS/monitor_agent.py" \
  --interval 8 \
  --api-base http://127.0.0.1:8000/api &
AGENT_PID=$!
sleep 1

if kill -0 "$AGENT_PID" 2>/dev/null; then
  echo -e "${GREEN}✓  Monitor agent running (PID $AGENT_PID)${RESET}"
else
  echo -e "${RED}⚠  Monitor agent exited (check tesseract/display)${RESET}"
fi

# ── 6. Optional demo replay ───────────────────────────────
if [ "$DEMO" -eq 1 ]; then
  echo ""
  echo -e "${CYAN}→  Starting demo replay session …${RESET}"
  python "$SCRIPTS/replay_demo_session.py" \
    --api-base http://127.0.0.1:8000/api &
  REPLAY_PID=$!
  echo -e "${GREEN}✓  Demo replay running (PID $REPLAY_PID)${RESET}"
fi

# ── 7. Summary ────────────────────────────────────────────
echo ""
echo -e "${BOLD}${GREEN}  ✅  Focus Guardian is running!${RESET}"
echo -e "     Dashboard →  ${BOLD}http://127.0.0.1:8000/${RESET}"
echo -e "     Admin     →  ${BOLD}http://127.0.0.1:8000/admin/${RESET}"
echo ""
echo -e "  Press ${BOLD}Ctrl+C${RESET} to stop all processes."
echo ""

# ── 8. Wait & cleanup on exit ─────────────────────────────
cleanup() {
  echo ""
  echo -e "${CYAN}  Shutting down …${RESET}"
  kill "$DJANGO_PID" 2>/dev/null || true
  kill "$AGENT_PID"  2>/dev/null || true
  [ -n "${REPLAY_PID:-}" ] && kill "$REPLAY_PID" 2>/dev/null || true
  echo -e "${GREEN}  Bye! 👋${RESET}"
}
trap cleanup EXIT INT TERM
wait "$DJANGO_PID"
