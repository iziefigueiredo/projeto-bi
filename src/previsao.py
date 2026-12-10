"""Previsão mensal de internações e dias-leito no RS. Uso: python previsao.py

Treino: jan/2023 a dez/2024. Teste: jan a jun/2025, só meses completos
(a partir de jul/2025 a permanência registrada cai, o que sugere AIHs ainda não processadas).
Dias-leito do mês = soma da permanência das internações iniciadas no mês (aproximação da ocupação).
Modelo principal, escolhido antes do teste: tendência linear com sazonalidade mensal
multiplicativa (decomposição clássica). Comparado com dois palpites simples:
média mensal de 2024 e o mesmo mês do ano anterior (sazonal ingênuo).
Depois da validação, o modelo é reajustado com todos os meses completos (jan/2023 a jun/2025)
e projeta jul a dez/2025.
"""
import numpy as np
import pandas as pd
from comum import RAIZ

R = RAIZ / "resultados"
FIM_TREINO, FIM_TESTE = "2024-12-01", "2025-06-01"
SERIES = {"internacoes": "Internações", "dias_leito": "Dias-leito"}


def tendencia_sazonal(serie, meses_futuros):
    """Tendência linear (OLS no índice do mês) vezes índice sazonal médio de cada mês do ano."""
    t = np.arange(len(serie))
    inclinacao, intercepto = np.polyfit(t, serie.values, 1)
    tendencia = intercepto + inclinacao * t
    razao = pd.Series(serie.values / tendencia, index=serie.index)
    indice = razao.groupby(razao.index.month).mean()
    indice = indice / indice.mean()
    t_fut = np.arange(len(serie), len(serie) + len(meses_futuros))
    return pd.Series((intercepto + inclinacao * t_fut) * indice.reindex(meses_futuros.month).values, index=meses_futuros)


def media_ultimo_ano(serie, meses_futuros):
    return pd.Series(serie.iloc[-12:].mean(), index=meses_futuros)


def sazonal_ingenuo(serie, meses_futuros):
    return pd.Series([serie[m - pd.DateOffset(years=1)] for m in meses_futuros], index=meses_futuros)


METODOS = {"Tendência + sazonalidade (modelo)": tendencia_sazonal,
           "Média de 2024": media_ultimo_ano,
           "Mesmo mês de 2024": sazonal_ingenuo}


def avaliar(real, previsto):
    erro = previsto - real
    return {"MAE": erro.abs().mean(), "MAPE (%)": 100 * (erro.abs() / real).mean(),
            "viés do total (%)": 100 * (previsto.sum() / real.sum() - 1)}


mensal = pd.read_csv(R / "kpi_mensal.csv", parse_dates=["mes_ano"]).set_index("mes_ano")
treino = mensal.loc[:FIM_TREINO]
teste = mensal.loc[pd.Timestamp(FIM_TREINO) + pd.DateOffset(months=1):FIM_TESTE]

metricas, previsoes = [], []
for col, nome in SERIES.items():
    for metodo, funcao in METODOS.items():
        prev = funcao(treino[col], teste.index)
        metricas.append({"serie": nome, "metodo": metodo, **avaliar(teste[col], prev)})
        previsoes.append(pd.DataFrame({"mes_ano": teste.index, "serie": nome, "metodo": metodo,
                                       "previsto": prev.values, "observado": teste[col].values}))
metricas = pd.DataFrame(metricas)
metricas.to_csv(R / "previsao_metricas.csv", index=False)
pd.concat(previsoes).to_csv(R / "previsao_teste.csv", index=False)

# projeção para o gestor: modelo reajustado com todos os meses completos
completos = mensal.loc[:FIM_TESTE]
futuros = pd.date_range(pd.Timestamp(FIM_TESTE) + pd.DateOffset(months=1), periods=6, freq="MS")
proj = pd.DataFrame({"mes_ano": futuros})
for col in SERIES:
    proj[col] = tendencia_sazonal(completos[col], futuros).values
    proj[f"{col}_registrado"] = mensal[col].reindex(futuros).values
proj["leitos_ocupados"] = proj.dias_leito / proj.mes_ano.dt.days_in_month   # leitos ocupados em média por dia
# referência recomendada para dias-leito: média dos últimos 12 meses completos, em leitos ocupados por dia
ult12 = completos.iloc[-12:]
proj["leitos_media_12m"] = ult12.dias_leito.sum() / ult12.index.days_in_month.to_numpy().sum()
proj.to_csv(R / "previsao_projecao.csv", index=False)

pd.set_option("display.width", 160)
print(metricas.round(2).to_string(index=False))
print(proj.round(1).to_string(index=False))
