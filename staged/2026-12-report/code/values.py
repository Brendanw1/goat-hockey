"""Every result the report quotes, read from the files the tests wrote."""
import json
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parents[3]; S=R/'staged'; J=lambda p:json.load(open(S/p))
rg=J('2026-12-season-fix/out/rapm_gates.json'); W=['U1','U2','U3','U4']; tt=J('2026-12-season-fix/out/team_terms.json'); fp=J('2026-12-season-fix/out/fingerprints.json')
xg=J('2026-12-season-fix/out/xg_gates.json'); fg=J('2026-12-season-fix/out/features_gate.json'); d2=J('2026-12-season-fix/out/d2b.json'); em=J('2026-12-season-fix/out/entries_model.json'); cg=J('2026-12-season-fix/out/career_gates.json')
cr=J('2026-12-stint-rapm/out/crossing_gates.json'); er=J('2026-12-rush/out/entry_rulings.json'); r1=J('2026-12-rush/out/r1_r2.json'); r3=J('2026-12-rush/out/r3_r4.json')
pg=J('2026-12-fingerprints/out/gates.json'); bk=J('2026-12-fingerprints/out/bake.json'); go=J('2026-12-goal-tracking/out/goals.json'); tg=J('2026-12-goal-tracking/out/tags.json'); ex=J('2026-12-goal-tracking/out/extras.json')
mean=lambda v:float(np.mean(list(v)))
newD=[rg[w]['X']['def_D'] for w in W]; oldD=[rg[w]['production']['def_D'] for w in W]; offA=[rg[w]['X']['off_all'] for w in W]; mv=[rg[w]['movers']['rapm_net']-rg[w]['movers']['raw_net'] for w in W]
stints=sum(rg[w]['stints'] for w in W); ra=[tt[w]['r_rating'] for w in W]; rb=[tt[w]['r_rating_plus_new_team'] for w in W]; rc=[tt[w]['r_new_team_term_alone'] for w in W]
r15=r1['R1_table']['15']; rr=r1['R2_table']['W15_true6']; cov=pg['P2']['coverage']; vals_fp=fp['F1']['r_road']
rg0=J('2026-12-stint-rapm/out/rapm_gates.json'); mv0=[rg0[w]['movers']['rapm_net']-rg0[w]['movers']['raw_net'] for w in W]  # first run, before the season fix
