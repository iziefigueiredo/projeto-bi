"""Figuras estáticas (relatório e slides) em docs/img. Uso: python figuras.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.ticker
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from comum import carregar, RAIZ
OUT = RAIZ/"docs"/"img"; OUT.mkdir(parents=True, exist_ok=True); R = RAIZ/"resultados"
A, L, C = "#1F4E79", "#E07B39", "#6B7785"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
d = carregar()

# --- diagrama de componentes
fig, ax = plt.subplots(figsize=(13, 6.2)); ax.set_xlim(0, 13); ax.set_ylim(0, 6.2); ax.axis("off")
def box(x, y, w, h, t, fc="#EAF1F8", ec=A, fs=10, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", fc=fc, ec=ec, lw=1.4))
    ax.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)
def seta(x1, y1, x2, y2, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14, lw=1.4, color=C, ls=ls))
for x, t in [(0.1, "FONTES"), (3.55, "PIPELINE (local)"), (7.0, "ANÁLISE E BI (Colab)"), (10.4, "USO")]:
    ax.text(x+1.25, 5.95, t, ha="center", fontsize=11, fontweight="bold", color=A)
box(0.1, 4.3, 2.7, 1.2, "SIH/SUS (RD)\nDATASUS", fc="#FFFFFF"); box(0.1, 2.75, 2.7, 1.2, "CNES-PF\n(profissionais, dez/2024)", fc="#FFFFFF")
box(0.1, 1.2, 2.7, 1.2, "População municipal\nIBGE/SIDRA 2024", fc="#FFFFFF")
box(3.55, 3.5, 2.7, 1.8, "Banco analítico DuckDB\n(IC DAVINT/PUCRS: ETLT,\ngalaxy schema, testes dbt)", fc="#FFF3E8", ec=L)
box(3.55, 1.2, 2.7, 1.8, "extrair_recorte.py\nV01–V89 · RS · 2023–25\n→ parquet no repositório", fc="#FFF3E8", ec=L)
box(7.0, 3.9, 2.7, 1.4, "qualidade_kpis.py\nQualidade + KPIs", fc="#EAF1F8")
box(7.0, 2.35, 2.7, 1.2, "analise.py + previsao.py\nRegressões H1–H3\n+ previsão mensal", fc="#EAF1F8")
box(7.0, 0.8, 2.7, 1.2, "paineis.py\nDashboards Plotly", fc="#EAF1F8")
box(10.4, 3.5, 2.5, 1.8, "GitHub\ncódigo, dados, README\n+ notebook Colab", fc="#E9F5EC", ec="#3C8D5A")
box(10.4, 1.2, 2.5, 1.8, "Gestores de saúde\nPainel e previsão\nde dias-leito", fc="#E9F5EC", ec="#3C8D5A")
seta(2.9, 4.9, 3.5, 4.5); seta(2.9, 3.35, 3.5, 1.9); seta(2.9, 1.8, 3.5, 1.6); seta(4.9, 3.45, 4.9, 3.05)
seta(6.3, 2.1, 6.95, 4.4); seta(6.3, 2.1, 6.95, 2.95); seta(6.3, 2.1, 6.95, 1.4)
seta(9.8, 4.6, 10.35, 4.6); seta(9.8, 2.95, 10.35, 4.2); seta(9.8, 1.4, 10.35, 4.0); seta(11.65, 3.45, 11.65, 3.05)
ax.text(6.5, 0.25, "Dependências: Python 3.12 · duckdb · pandas · statsmodels · scikit-learn · plotly (requirements.txt)", ha="center", fontsize=9.5, color=C)
fig.savefig(OUT/"diagrama.png", dpi=170, bbox_inches="tight"); plt.close()

# --- tendência mensal
mes = pd.read_csv(R/"kpi_mensal.csv", parse_dates=["mes_ano"])
fig, ax = plt.subplots(figsize=(8, 3.8)); ax.bar(mes.mes_ano, mes.internacoes, width=22, color=A, label="Internações")
ax2 = ax.twinx(); ax2.plot(mes.mes_ano, mes.perm_media, color=L, lw=2, label="Permanência média"); ax2.spines["right"].set_visible(True)
ax.set_ylabel("Internações/mês"); ax2.set_ylabel("Dias"); ax.set_title("Internações e permanência média por mês", loc="left")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1+h2, l1+l2, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False, fontsize=9)
import matplotlib.dates as mdates
ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y")); ax.set_xlim(mes.mes_ano.min()-pd.Timedelta(days=20), mes.mes_ano.max()+pd.Timedelta(days=20))
fig.savefig(OUT/"tendencia.png", dpi=170, bbox_inches="tight"); plt.close()

# --- dispersão enfermagem x permanência
m = pd.read_csv(R/"kpi_municipios.csv"); m = m[m.internacoes >= 20]
fig, ax = plt.subplots(figsize=(7.5, 4.2)); ax.scatter(m.tecnicos_enf_1000, m.perm_media, s=m.internacoes/6+15, color=A, alpha=.65)
for _, r in m.nlargest(4, "internacoes").iterrows(): ax.annotate({431490:"Porto Alegre",432240:"Uruguaiana",431720:"Santa Rosa",432150:"Torres"}.get(int(r.cod6_hosp), ""), (r.tecnicos_enf_1000, r.perm_media), xytext=(6, 4), textcoords="offset points", fontsize=9)
ax.set_xlabel("Técnicos e auxiliares de enfermagem por mil habitantes"); ax.set_ylabel("Permanência média (dias)")
ax.set_title("Municípios com ≥20 internações (tamanho = nº de internações)", loc="left", fontsize=11)
fig.savefig(OUT/"dispersao.png", dpi=170, bbox_inches="tight"); plt.close()

# --- perfil
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
pf = d.groupby("faixa").DIAS_PERM.mean(); axs[0].bar(pf.index, pf.values, color=A); axs[0].set_title("Faixa etária", loc="left")
ut = d.groupby("uti").DIAS_PERM.mean(); axs[1].bar(["Sem UTI", "Com UTI"], ut.values, color=[A, L]); axs[1].set_title("Uso de UTI", loc="left")
ca = d.assign(c=d.CAR_INT.map({1: "Eletivo", 2: "Urgência"}).fillna("Outros acidentes\n(cód. 5–6)")).groupby("c").DIAS_PERM.mean()[["Eletivo", "Urgência", "Outros acidentes\n(cód. 5–6)"]]
axs[2].bar(ca.index, ca.values, color=A); axs[2].set_title("Caráter da internação", loc="left")
for a in axs:
    a.set_ylabel("Dias" if a is axs[0] else ""); [a.text(p.get_x()+p.get_width()/2, p.get_height()+.1, f"{p.get_height():.1f}", ha="center", fontsize=9) for p in a.patches]
fig.suptitle("Permanência média (dias) por perfil", x=0.01, ha="left", fontsize=12); fig.tight_layout()
fig.savefig(OUT/"perfil.png", dpi=170, bbox_inches="tight"); plt.close()

# --- regressões
r = pd.read_csv(R/"regressoes.csv"); r = r[r.cenario == "Principal"].copy()
r["lo"] = 100*(np.exp(r.ic_inf)-1); r["hi"] = 100*(np.exp(r.ic_sup)-1)
CORES = {"Sem controle": C, "Só UTI": "#9DB4CC", "Só porte": L, "Porte e UTI": A}
ROT = {"Sem controle": "sem controle", "Só UTI": "só UTI", "Só porte": "só porte", "Porte e UTI": "porte e UTI"}
CURTO = {"Técnicos e auxiliares de enfermagem": "Técnicos/aux. enfermagem"}
fig, ax = plt.subplots(figsize=(8, 5.4)); ys = np.arange(len(r))[::-1]
for y, (_, w) in zip(ys, r.iterrows()):
    ax.errorbar(w.efeito_pct, y, xerr=[[w.efeito_pct-w.lo], [w.hi-w.efeito_pct]], fmt="o", color=CORES[w.especificacao], capsize=3)
ax.set_yticks(ys); ax.set_yticklabels([f"{CURTO.get(a, a)} · {ROT[b]}" for a, b in zip(r.categoria, r.especificacao)], fontsize=8.5)
for k in (3.5, 7.5): ax.axhline(len(r)-1-k+0.0, color="#DDD", lw=.8)
ax.axvline(0, color="k", ls="--", lw=1); ax.set_xlabel("Variação % da permanência para +1 profissional por mil habitantes (IC 95%)")
ax.set_title("Efeito por categoria e controles: o sinal inverte com o porte, não com a UTI", loc="left", fontsize=10.5)
fig.savefig(OUT/"regressoes.png", dpi=170, bbox_inches="tight"); plt.close()

# --- previsão mensal: observado, teste (jan-jun/2025) e projeção (jul-dez/2025)
mes = pd.read_csv(R/"kpi_mensal.csv", parse_dates=["mes_ano"]); pt = pd.read_csv(R/"previsao_teste.csv", parse_dates=["mes_ano"])
pj = pd.read_csv(R/"previsao_projecao.csv", parse_dates=["mes_ano"])
fig, axs = plt.subplots(1, 2, figsize=(12, 4.2))
for ax, col, nome in zip(axs, ["internacoes", "dias_leito"], ["Internações", "Dias-leito"]):
    ax.axvspan(pd.Timestamp("2024-12-16"), pd.Timestamp("2025-06-16"), color="#EAF1F8", lw=0)
    ax.axvspan(pd.Timestamp("2025-06-16"), pd.Timestamp("2025-12-16"), color="#F3F3F3", lw=0)
    ax.plot(mes.mes_ano, mes[col], color=C, lw=1.6, marker="o", ms=3, label="Registrado")
    t_ = pt[(pt.serie == nome) & (pt.metodo.str.startswith("Tendência"))]
    ax.plot(t_.mes_ano, t_.previsto, color=A, lw=2.2, label="Modelo (teste)")
    b_ = pt[(pt.serie == nome) & (pt.metodo == "Média de 2024")]
    ax.plot(b_.mes_ano, b_.previsto, color="#9DB4CC", lw=2, ls=":", label="Média de 2024")
    ax.plot(pj.mes_ano, pj[col], color=L, lw=2.2, ls="--", label="Projeção")
    ax.set_title(f"{nome} por mês", loc="left"); ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}".replace(",", ".")))
    ax.text(pd.Timestamp("2025-03-16"), ax.get_ylim()[1], "teste", ha="center", va="top", fontsize=9, color=A)
    ax.text(pd.Timestamp("2025-09-16"), ax.get_ylim()[1], "meses\nincompletos", ha="center", va="top", fontsize=9, color=C)
h, l = axs[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, -0.04))
fig.tight_layout(rect=(0, 0.06, 1, 1))
fig.savefig(OUT/"previsao.png", dpi=170, bbox_inches="tight"); plt.close(); print("ok")
