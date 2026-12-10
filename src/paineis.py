"""Gera dashboards/painel.html (Plotly). Uso: python paineis.py"""
import numpy as np, pandas as pd, plotly.express as px, plotly.graph_objects as go
from comum import carregar, RAIZ
d = carregar(); R = RAIZ/"resultados"
kg = pd.read_csv(R/"kpi_geral.csv", index_col=0).iloc[:,0]; mun = pd.read_csv(R/"kpi_municipios.csv")
mes = pd.read_csv(R/"kpi_mensal.csv", parse_dates=["mes_ano"]); reg = pd.read_csv(R/"regressoes.csv")
pm = pd.read_csv(R/"previsao_metricas.csv"); pt = pd.read_csv(R/"previsao_teste.csv", parse_dates=["mes_ano"])
pj = pd.read_csv(R/"previsao_projecao.csv", parse_dates=["mes_ano"])
T = dict(template="plotly_white")
figs = []

# Painel 1 — visão geral
f = go.Figure(); f.add_bar(x=mes.mes_ano, y=mes.internacoes, name="Internações", marker_color="#4C78A8")
f.add_scatter(x=mes.mes_ano, y=mes.perm_media, name="Permanência média (dias)", yaxis="y2", line=dict(color="#E45756"))
f.update_layout(title="Internações por mês e permanência média", yaxis2=dict(overlaying="y", side="right", title="dias", tickformat=".1f"), **T)
figs.append(("1. Visão geral", f))
# Painel 2 — equipe x permanência: município no hover, seletor da categoria de equipe e filtro por ano no ranking
m2 = mun[mun.internacoes >= 20].copy()
CATP = {"enfermeiros_1000": "Enfermeiros", "tecnicos_enf_1000": "Técnicos e auxiliares de enfermagem", "medicos_1000": "Médicos"}
s = go.Figure()
for i, (col, nome_) in enumerate(CATP.items()):
    s.add_scatter(x=m2[col], y=m2.perm_media, mode="markers", name=nome_, visible=(i == 0), text=m2.municipio, customdata=m2[["internacoes"]],
                  marker=dict(color="#4C78A8", opacity=.7, size=(m2.internacoes**0.5)*1.1+6),
                  hovertemplate="<b>%{text}</b><br>%{x:.1f} por mil hab.<br>Permanência média: %{y:.1f} dias<br>%{customdata[0]} internações<extra></extra>")
s.update_layout(title="Equipe por mil habitantes × permanência média (municípios com ≥20 internações)", yaxis_title="Permanência média (dias)",
    xaxis_title=f"{CATP['enfermeiros_1000']} por mil habitantes", showlegend=False, **T,
    updatemenus=[dict(buttons=[dict(label=nome_, method="update", args=[{"visible": [j == i for j in range(3)]}, {"xaxis.title.text": f"{nome_} por mil habitantes"}])
                               for i, nome_ in enumerate(CATP.values())], x=0, y=1.0, xanchor="left", yanchor="bottom")], margin=dict(t=120, b=90))
s.add_annotation(text="Associação bruta; não ajusta porte nem gravidade (ver painel 4)", xref="paper", yref="paper", x=0, y=-0.3, showarrow=False)
figs.append(("2. Equipe × permanência", s))
top = mun.nlargest(15, "internacoes")["cod6_hosp"].astype(str).tolist()
rk = d[d.cod6_hosp.isin(top)].groupby(["municipio", "ano"]).DIAS_PERM.agg(["mean", "size"]).reset_index()
rk_all = d[d.cod6_hosp.isin(top)].groupby("municipio").DIAS_PERM.agg(["mean", "size"]).reset_index().assign(ano="Todos")
rk = pd.concat([rk_all, rk]); ordem = rk_all.sort_values("mean").municipio.tolist(); anos = ["Todos", 2023, 2024, 2025]
g = go.Figure()
for i, a_ in enumerate(anos):
    t_ = rk[rk.ano == a_].set_index("municipio").reindex(ordem).reset_index()
    g.add_bar(x=t_["mean"], y=t_.municipio, orientation="h", visible=(i == 0), marker_color="#4C78A8", text=t_["mean"].round(1), textangle=0, customdata=t_[["size"]],
              hovertemplate="<b>%{y}</b><br>%{x:.1f} dias<br>%{customdata[0]} internações<extra></extra>")
g.update_layout(title="Permanência média nos 15 municípios com mais internações", xaxis_title="dias", height=560, **T,
    updatemenus=[dict(buttons=[dict(label=str(a_), method="update", args=[{"visible": [j == i for j in range(4)]}]) for i, a_ in enumerate(anos)], x=0, y=1.0, xanchor="left", yanchor="bottom")], margin=dict(t=120))
figs.append(("2b. Ranking dos 15 municípios com mais internações (filtro por ano)", g))
# Painel 3 — perfil
pf = d.groupby("faixa").agg(n=("N_AIH","size"), perm=("DIAS_PERM","mean")).reset_index()
figs.append(("3. Perfil: faixa etária", px.bar(pf, x="faixa", y="perm", text=pf.perm.round(1), title="Permanência média por faixa etária", labels={"perm":"dias","faixa":""}, **T).update_traces(marker_color="#4C78A8")))
pc = d.assign(sexo=d.SEXO.map({1:"Masculino",3:"Feminino"}), carater=d.CAR_INT.map({1:"Eletivo",2:"Urgência",5:"Outros acid. (5–6)",6:"Outros acid. (5–6)"})).melt(
    id_vars="DIAS_PERM", value_vars=["sexo","carater","lesao"], var_name="dim", value_name="cat").groupby(["dim","cat"]).DIAS_PERM.mean().reset_index()
figs.append(("3b. Perfil: sexo, caráter, tipo de lesão", px.bar(pc, x="cat", y="DIAS_PERM", facet_col="dim", title="Permanência média por sexo, caráter da internação e grupo CID (S, T, outras)",
    labels={"DIAS_PERM":"dias","cat":""}, **T).update_xaxes(matches=None).for_each_annotation(lambda a: a.update(text={"dim=sexo": "Sexo", "dim=carater": "Caráter", "dim=lesao": "Grupo CID"}.get(a.text, a.text))).update_traces(marker_color="#4C78A8")))
# Painel 4 — regressões
r = reg[reg.cenario.isin(["Principal", "Sem Porto Alegre"])].copy(); r["rot"] = r.categoria.str.replace("Técnicos e auxiliares de enfermagem", "Técnicos/aux. enf.") + " · " + r.especificacao
r["lo"] = 100*(np.exp(r.ic_inf)-1); r["hi"] = 100*(np.exp(r.ic_sup)-1)
fg = go.Figure(); rotulos = list(dict.fromkeys(r.rot)); pos = {t: i for i, t in enumerate(rotulos)}
for cen, cor, off in [("Principal", "#4C78A8", -0.16), ("Sem Porto Alegre", "#F58518", 0.16)]:
    s_ = r[r.cenario == cen]
    fg.add_scatter(x=s_.efeito_pct, y=[pos[t] + off for t in s_.rot], mode="markers", name=cen, marker=dict(color=cor, size=9), text=s_.rot, customdata=s_[["p", "p_bonf"]],
                   hovertemplate="%{text}<br>%{x:.1f}% (p=%{customdata[0]:.3f}; Bonferroni %{customdata[1]:.3f})<extra></extra>",
                   error_x=dict(type="data", symmetric=False, array=s_.hi-s_.efeito_pct, arrayminus=s_.efeito_pct-s_.lo))
fg.add_vline(x=0, line_dash="dash"); fg.update_layout(title="Efeito de +1 profissional/mil hab. sobre (1 + dias de permanência), % e IC 95%", xaxis_title="variação %", height=720, **T)
fg.update_yaxes(tickvals=list(range(len(rotulos))), ticktext=rotulos, autorange="reversed")
figs.append(("4. Regressões (H1–H3)", fg))
# Painel 5 — previsão mensal (seletor: internações ou dias-leito)
pv = go.Figure(); COLS = {"Internações": "internacoes", "Dias-leito": "dias_leito"}
for i, (nome_, col) in enumerate(COLS.items()):
    vis = i == 0
    pv.add_scatter(x=mes.mes_ano, y=mes[col], name="Registrado", visible=vis, line=dict(color="#6B7785"), mode="lines+markers")
    t_ = pt[(pt.serie == nome_) & pt.metodo.str.startswith("Tendência")]
    pv.add_scatter(x=t_.mes_ano, y=t_.previsto, name="Modelo (teste jan–jun/2025)", visible=vis, line=dict(color="#1F4E79", width=3))
    b_ = pt[(pt.serie == nome_) & (pt.metodo == "Média de 2024")]
    pv.add_scatter(x=b_.mes_ano, y=b_.previsto, name="Média de 2024", visible=vis, line=dict(color="#9DB4CC", dash="dot", width=3))
    pv.add_scatter(x=pj.mes_ano, y=pj[col], name="Projeção (jul–dez/2025)", visible=vis, line=dict(color="#E07B39", dash="dash", width=3))
pv.add_vrect(x0="2024-12-16", x1="2025-06-16", fillcolor="#EAF1F8", line_width=0, layer="below", annotation_text="teste", annotation_position="top left")
pv.add_vrect(x0="2025-06-16", x1="2025-12-16", fillcolor="#F3F3F3", line_width=0, layer="below", annotation_text="provavelmente incompletos", annotation_position="top left")
pv.update_layout(title="Previsão mensal: treino jan/2023–dez/2024, teste jan–jun/2025", height=520, **T, margin=dict(t=120),
    updatemenus=[dict(buttons=[dict(label=nome_, method="update", args=[{"visible": [j // 4 == i for j in range(8)]}]) for i, nome_ in enumerate(COLS)], x=0, y=1.0, xanchor="left", yanchor="bottom")])
figs.append(("5. Previsão mensal de internações e dias-leito", pv))

for _, g_ in figs:
    g_.update_layout(font=dict(family="Arial", size=13))
    if not g_.layout.updatemenus: g_.update_layout(margin=dict(t=60, l=50, r=20, b=60))
fmt = lambda k, v: (f"{v:,.0f}".replace(",", ".") if k in ("Internações", "Dias-leito ocupados", "Custo médio (R$)") else f"{v:.1f}".replace(".", ","))
cards = "".join(f"<div class=c><b>{fmt(k, v)}</b><span>{k}</span></div>" for k, v in kg.items())
body = "".join(f"<h2>{t}</h2>"+fig.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False) for i, (t, fig) in enumerate(figs))
m_ = pm.set_index(["serie", "metodo"])["MAPE (%)"]
nota = (f"<p class=n>Erro médio mensal (MAPE) no teste de jan a jun/2025: internações, modelo {m_['Internações', 'Tendência + sazonalidade (modelo)']:.1f}% "
        f"contra {m_['Internações', 'Média de 2024']:.1f}% da média de 2024; dias-leito, modelo {m_['Dias-leito', 'Tendência + sazonalidade (modelo)']:.1f}% "
        f"contra {m_['Dias-leito', 'Média de 2024']:.1f}%. De jul a dez/2025 os registros provavelmente ainda estão incompletos.</p>")
html = f"""<!doctype html><meta charset=utf-8><title>Internações por acidente de transporte — RS</title><style>
body{{font-family:Arial;max-width:1000px;margin:auto;padding:16px;color:#222}}.k{{display:flex;flex-wrap:wrap;gap:10px}}
.c{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:130px}}.c b{{display:block;font-size:22px}}.c span{{font-size:12px;color:#666}}
.n{{font-size:13px;color:#555}}</style><h1>Internações por acidente de transporte no RS, 2023–2025</h1>
<div class=k>{cards}</div>{body}{nota}"""
(RAIZ/"dashboards"/"painel.html").write_text(html); print("ok", len(html)//1024, "KB")
