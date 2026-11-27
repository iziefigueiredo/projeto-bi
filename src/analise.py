"""Regressões (H1-H3) e previsão. Uso: python analise.py"""
import numpy as np, pandas as pd, statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor
from comum import carregar, RAIZ
d = carregar()
CATS = {"medicos_1000": "Médicos", "enfermeiros_1000": "Enfermeiros", "tecnicos_enf_1000": "Técnicos e auxiliares de enfermagem"}
BASE = "C(faixa) + C(SEXO) + C(CAR_INT) + C(lesao) + C(ano)"
GRAV = " + uti + log_pop"   # controles de porte e gravidade (H3)

def ajusta(df, x, controles, cluster="cod6_hosp"):
    m = smf.ols(f"y ~ {x} + {BASE}{controles}", df).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(df[cluster])[0]})
    b, ic = m.params[x], m.conf_int().loc[x]
    # efeito de +1 profissional/mil hab. em % sobre (1+dias)
    return dict(coef=b, ic_inf=ic[0], ic_sup=ic[1], p=m.pvalues[x], efeito_pct=100*(np.exp(b)-1), n=int(m.nobs), clusters=df[cluster].nunique())

ESP = {"Sem controle": "", "Só UTI": " + uti", "Só porte": " + log_pop", "Porte e UTI": GRAV}
linhas = []
cenarios = {"Principal": d, "Sem Porto Alegre": d[d.municipio != "Porto Alegre"], "Sem óbitos": d[~d.MORTE]}
for cen, df in cenarios.items():
    for x, nome in CATS.items():
        for esp, ctrl in ESP.items():
            linhas.append(dict(cenario=cen, categoria=nome, especificacao=esp, **ajusta(df, x, ctrl)))
# complementar: equipe do hospital (log(1+n)), cluster por hospital; sem controle de porte do hospital
for x, nome in {"h_medicos": "Médicos", "h_enfermeiros": "Enfermeiros", "h_tecnicos_enf": "Técnicos e auxiliares de enfermagem"}.items():
    d["lx"] = np.log1p(d[x])
    for esp, ctrl in {"Sem controle": "", "Só UTI": " + uti"}.items():
        linhas.append(dict(cenario="Hospitalar (log profissionais)", categoria=nome, especificacao=esp, **ajusta(d, "lx", ctrl, "CNES")))
reg = pd.DataFrame(linhas)
reg["p_bonf"] = (3*reg.p).clip(upper=1)   # 3 categorias testadas por cenário e especificação
reg.to_csv(RAIZ/"resultados"/"regressoes.csv", index=False)

# modelo conjunto: as três categorias na mesma regressão (as ofertas são correlacionadas)
mc = smf.ols(f"y ~ {' + '.join(CATS)} + {BASE}{GRAV}", d).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.cod6_hosp)[0]})
conj = pd.DataFrame({"categoria": list(CATS.values()), "efeito_pct": [100*(np.exp(mc.params[k])-1) for k in CATS],
                     "p": [mc.pvalues[k] for k in CATS]}); conj.to_csv(RAIZ/"resultados"/"modelo_conjunto.csv", index=False)
mun_ = d.drop_duplicates("cod6_hosp")[list(CATS)+["log_pop"]]
mun_.corr().round(3).to_csv(RAIZ/"resultados"/"correlacao_exposicoes.csv")
print(conj.round(3).to_string())
pd.set_option("display.width", 200)
print(reg.assign(p=reg.p.round(3), p_bonf=reg.p_bonf.round(3), efeito_pct=reg.efeito_pct.round(1))[["cenario","categoria","especificacao","efeito_pct","p","p_bonf","clusters"]].to_string())

# previsão: treino 2023-24, teste 2025; sem UTI e sem óbito (só conhecidos na admissão)
d["sexo_f"] = (d.SEXO == 3).astype(int); d["lesao_i"] = d.lesao.map({"S":0,"T":1,"outras":2})
F = ["IDADE","sexo_f","CAR_INT","lesao_i","mes","medicos_1000","enfermeiros_1000","tecnicos_enf_1000","log_pop"]
tr, te = d[d.ano <= 2024].copy(), d[d.ano == 2025].copy()
gb = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, random_state=0).fit(tr[F], tr.DIAS_PERM)
te["pred"] = np.clip(gb.predict(te[F]), 0, None)
te["base"] = tr.DIAS_PERM.median(); te["base_media"] = tr.DIAS_PERM.mean()
mae = lambda a, b: float(np.mean(np.abs(a - b)))
real = te.DIAS_PERM.sum()
met = {"MAE modelo (dias)": mae(te.DIAS_PERM, te.pred), "MAE mediana (dias)": mae(te.DIAS_PERM, te.base),
       "MAE média (dias)": mae(te.DIAS_PERM, te.base_media), "dias-leito reais 2025": real,
       "dias-leito previstos (modelo)": te.pred.sum(), "dias-leito previstos (mediana)": te.base.sum(),
       "dias-leito previstos (média)": te.base_media.sum()}
for k in ["modelo", "mediana", "média"]:
    met[f"viés {k} (%)"] = 100*(met[f"dias-leito previstos ({k})"]/real-1)
pd.Series(met, name="valor").to_csv(RAIZ/"resultados"/"previsao_metricas.csv")
print(pd.Series(met).round(2).to_string())
mun = te.groupby("municipio").agg(real=("DIAS_PERM","sum"), previsto=("pred","sum"), base_media=("base_media","sum"), n=("N_AIH","size")).reset_index()
mun.to_csv(RAIZ/"resultados"/"previsao_municipios.csv", index=False)
from sklearn.metrics import r2_score
print("R2 por internação:", round(r2_score(te.DIAS_PERM, te.pred),3), "| município (dias-leito):", round(np.corrcoef(mun.real, mun.previsto)[0,1]**2,3))

# poder explicativo (R² do OLS em log(1+dias)): perfil, UTI e equipe
EQ = "medicos_1000 + enfermeiros_1000 + tecnicos_enf_1000"; PF = "C(faixa) + C(SEXO) + C(CAR_INT) + C(lesao)"
r2 = {"Equipe municipal (3 categorias)": EQ, "UTI": "uti", "Perfil (idade, sexo, caráter, lesão)": PF,
      "Perfil + UTI": f"{PF} + uti", "Perfil + UTI + equipe": f"{PF} + uti + {EQ}"}
r2 = pd.Series({k: smf.ols("y ~ " + v, d).fit().rsquared for k, v in r2.items()}, name="R2")
r2.to_csv(RAIZ/"resultados"/"r2_blocos.csv"); print(r2.round(3).to_string())
