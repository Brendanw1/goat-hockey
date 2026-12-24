while pgrep -f run_rapm.py >/dev/null; do sleep 3; done
/Users/brendanwaterval/Projects/LLM_knowledgeBase/.venv/bin/python -W ignore run_career.py > ../out/career.log 2>&1
/Users/brendanwaterval/Projects/LLM_knowledgeBase/.venv/bin/python -W ignore run_team_terms.py > ../out/team_terms.log 2>&1
