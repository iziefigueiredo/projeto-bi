"""Gera dashboards/painel.html (Plotly). Uso: python paineis.py"""
import pandas as pd, plotly.express as px, plotly.graph_objects as go
from comum import carregar, RAIZ
d = carregar(); R = RAIZ/"resultados"
kg = pd.read_csv(R/"kpi_geral.csv", index_col=0).iloc[:,0]; mun = pd.read_csv(R/"kpi_municipios.csv")
mes = pd.read_csv(R/"kpi_mensal.csv", parse_dates=["mes_ano"]); reg = pd.read_csv(R/"regressoes.csv")
pm = pd.read_csv(R/"previsao_metricas.csv", index_col=0).iloc[:,0]; pmun = pd.read_csv(R/"previsao_municipios.csv")
T = dict(template="plotly_white")
figs = []

# Painel 1 — visão geral
f = go.Figure(); f.add_bar(x=mes.mes_ano, y=mes.internacoes, name="Internações", marker_color="#4C78A8")
f.add_scatter(x=mes.mes_ano, y=mes.perm_media, name="Permanência média (dias)", yaxis="y2", line=dict(color="#E45756"))
f.update_layout(title="Internações por mês e permanência média", yaxis2=dict(overlaying="y", side="right", title="dias"), **T)
figs.append(("1. Visão geral", f))
# Painel 2 — equipe x permanência
m2 = mun[mun.internacoes >= 20].copy()
s = px.scatter(m2, x="enfermeiros_1000", y="perm_media", size="internacoes", hover_name="cod6_hosp",
               hover_data=["tecnicos_enf_1000","medicos_1000"], labels={"enfermeiros_1000":"Enfermeiros por mil hab.","perm_media":"Permanência média (dias)"},
               title="Enfermeiros por mil habitantes × permanência média (municípios com ≥20 internações)", **T)
s.update_traces(marker=dict(color="#4C78A8", opacity=.7)); s.add_annotation(text="Associação bruta; não ajusta porte nem gravidade (ver painel 4)", xref="paper", yref="paper", x=0, y=-0.18, showarrow=False)
figs.append(("2. Equipe × permanência", s))
nome = d.drop_duplicates("cod6_hosp").set_index("cod6_hosp").municipio
top = mun.nlargest(15, "internacoes").assign(municipio=lambda x: x.cod6_hosp.astype(str).map(nome)).sort_values("perm_media")
figs.append(("2b. Top 15 municípios por volume", px.bar(top, x="perm_media", y="municipio", orientation="h", text=top.perm_media.round(1),
    title="Permanência média nos 15 municípios com mais internações", labels={"perm_media":"dias","municipio":""}, **T).update_traces(marker_color="#4C78A8")))
# Painel 3 — perfil
pf = d.groupby("faixa").agg(n=("N_AIH","size"), perm=("DIAS_PERM","mean")).reset_index()
figs.append(("3. Perfil: faixa etária", px.bar(pf, x="faixa", y="perm", text=pf.perm.round(1), title="Permanência média por faixa etária", labels={"perm":"dias","faixa":""}, **T).update_traces(marker_color="#4C78A8")))
pc = d.assign(sexo=d.SEXO.map({1:"Masculino",3:"Feminino"}), carater=d.CAR_INT.map({1:"Eletivo",2:"Urgência",5:"Outras",6:"Outras"})).melt(
    id_vars="DIAS_PERM", value_vars=["sexo","carater","lesao"], var_name="dim", value_name="cat").groupby(["dim","cat"]).DIAS_PERM.mean().reset_index()
figs.append(("3b. Perfil: sexo, caráter, tipo de lesão", px.bar(pc, x="cat", y="DIAS_PERM", facet_col="dim", title="Permanência média por sexo, caráter da internação e grupo CID (S, T, outras)",
    labels={"DIAS_PERM":"dias","cat":""}, **T).update_xaxes(matches=None).update_traces(marker_color="#4C78A8")))
# Painel 4 — regressões
r = reg[reg.cenario.isin(["Principal","Sem Porto Alegre"])].copy(); r["rot"] = r.categoria + " — " + r.especificacao
import numpy as np
r["lo"] = 100*(np.exp(r.ic_inf)-1); r["hi"] = 100*(np.exp(r.ic_sup)-1)
fg = go.Figure()
for cen, cor in [("Principal","#4C78A8"),("Sem Porto Alegre","#F58518")]:
    s_ = r[r.cenario == cen]
    fg.add_scatter(x=s_.efeito_pct, y=s_.rot, mode="markers", name=cen, marker=dict(color=cor, size=9),
                   error_x=dict(type="data", symmetric=False, array=s_.hi-s_.efeito_pct, arrayminus=s_.efeito_pct-s_.lo))
fg.add_vline(x=0, line_dash="dash"); fg.update_layout(title="Efeito de +1 profissional/mil hab. sobre a permanência (% e IC 95%)", xaxis_title="variação %", height=520, **T)
figs.append(("4. Regressões (H1–H3)", fg))
# Painel 5 — previsão
pr = pmun.nlargest(12, "real").melt(id_vars="municipio", value_vars=["real","previsto"], var_name="serie", value_name="dias_leito")
figs.append(("5. Previsão de dias-leito 2025", px.bar(pr, x="municipio", y="dias_leito", color="serie", barmode="group",
    title="Dias-leito 2025: observado × previsto (treino 2023–24)", **T)))

for _, g in figs: g.update_layout(font=dict(family="Arial", size=13), margin=dict(t=60, l=50, r=20, b=60))
cards = "".join(f"<div class=c><b>{v:,.1f}</b><span>{k}</span></div>".replace(",", ".") for k, v in kg.items())
body = "".join(f"<h2>{t}</h2>"+fig.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False) for i, (t, fig) in enumerate(figs))
nota = (f"<p class=n>Previsão: MAE {pm['MAE modelo (dias)']:.2f} dias (modelo) vs {pm['MAE mediana (dias)']:.2f} (mediana); "
        f"viés nos dias-leito totais {pm['viés modelo (%)']:+.1f}% vs {pm['viés mediana (%)']:+.1f}%. Dados de 2025 incompletos no fim do ano.</p>")
html = f"""<!doctype html><meta charset=utf-8><title>Internações por acidente de transporte — RS</title><style>
body{{font-family:Arial;max-width:1000px;margin:auto;padding:16px;color:#222}}.k{{display:flex;flex-wrap:wrap;gap:10px}}
.c{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:130px}}.c b{{display:block;font-size:22px}}.c span{{font-size:12px;color:#666}}
.n{{font-size:13px;color:#555}}</style><h1>Internações por acidente de transporte no RS, 2023–2025</h1>
<div class=k>{cards}</div>{body}{nota}"""
(RAIZ/"dashboards"/"painel.html").write_text(html); print("ok", len(html)//1024, "KB")
