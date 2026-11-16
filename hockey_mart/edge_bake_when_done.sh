#!/bin/zsh
# Waits for the EDGE pull to exit, then rebuilds everything with the complete
# data (players.json edge block for all 1,041 skaters × 2 seasons), rebuilds
# the site, restarts, commits. One-shot.
cd "$(dirname "$0")/.." || exit 1
PY="$HOME/Projects/LLM_knowledgeBase/.venv/bin/python"
LOG=hockey_mart/edge_bake.log

while pgrep -f "nhl_direct.py --edge" >/dev/null 2>&1; do sleep 60; done

{
  echo "=== EDGE bake start $(date) ==="
  $PY pipeline/build_players.py || echo "FAILED build_players"
  cd web || exit 1
  npm run build || echo "FAILED npm build"
  lsof -ti :3000 | xargs kill 2>/dev/null
  sleep 1
  (nohup npm start > /tmp/goat-hockey-web.log 2>&1 &)
  sleep 4
  curl -s -o /dev/null -w "site after EDGE bake: %{http_code}\n" http://localhost:3000/players/514
  cd ..
  git add -A
  git commit -q -m "feat(pipeline+web): EDGE skating data complete — all skaters, both seasons baked into player pages" || echo "nothing to commit"
  git push -q 2>&1 | grep -vE "lfs|Large|warning"
  echo "=== EDGE bake done $(date) ==="
} >> "$LOG" 2>&1
