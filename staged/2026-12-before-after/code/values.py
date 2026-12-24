import json
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[3]; S=R/'staged'; X=S/'2026-12-xg-refit/out'; C=S/'2026-12-current-season'; O=R/'docs/research/2026-12-before-after'
J=lambda p: json.load(open(p))
sb,an,te,d2,g30=J(X/'site_before.json'),J(X/'analysis.json'),J(X/'test.json'),J(X/'diagnose2.json'),J(C/'out/gates_30.json')
t25,t26=pd.read_csv(X/'site_before.csv'),pd.read_csv(X/'table_skaters_2026.csv'); k25,k26=pd.read_csv(X/'table_goalies_2025.csv'),pd.read_csv(X/'table_goalies_2026.csv')
t26['p_site'],t26['p_new']=t26.r_old,t26.r_mid; t26['move']=t26.p_site-t26.p_new
tb,ta=J(C/'before/teams.json')['rows'],J(R/'hockey_mart/data/export/web/teams.json')['rows']
PN={'C':'Centers','L':'Left wings','R':'Right wings','D':'Defensemen'}
who=lambda name,t=t25: t[t.name==name].iloc[0]
