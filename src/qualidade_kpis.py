"""Controles de qualidade e KPIs. Uso: python -I src/qualidade_kpis.py"""
import pandas as pd
from comum import carregar, RAIZ
d = carregar()
q = {
 "linhas": len(d), "N_AIH duplicados": int(d.N_AIH.duplicated().sum()),
 "municípios": d.cod6_hosp.nunique(), "hospitais": d.CNES.nunique(),
 "nulos em campos-chave": int(d[["DIAS_PERM","IDADE","SEXO","CAR_INT","pop","enfermeiros_1000"]].isna().sum().sum()),
 "permanência negativa": int((d.DIAS_PERM < 0).sum()), "permanência > 90 dias": int((d.DIAS_PERM > 90).sum()),
 "sem população/equipe": int(d["pop"].isna().sum()),
 "saída antes da internação": int((pd.to_datetime(d.DT_SAIDA) < pd.to_datetime(d.DT_INTER)).sum()),
}
pd.Series(q, name="valor").to_csv(RAIZ/"resultados"/"qualidade.csv")
print(pd.Series(q).to_string())

mun = d.groupby(["cod6_hosp","municipio"]).agg(
    internacoes=("N_AIH","size"), perm_media=("DIAS_PERM","mean"), perm_mediana=("DIAS_PERM","median"),
    dias_leito=("DIAS_PERM","sum"), pct_uti=("uti","mean"), letalidade=("MORTE","mean"),
    pop=("pop","first"), medicos_1000=("medicos_1000","first"),
    enfermeiros_1000=("enfermeiros_1000","first"), tecnicos_enf_1000=("tecnicos_enf_1000","first")).reset_index()
mun.to_csv(RAIZ/"resultados"/"kpi_municipios.csv", index=False)
mes = d.groupby("mes_ano").agg(internacoes=("N_AIH","size"), dias_leito=("DIAS_PERM","sum"),
                               perm_media=("DIAS_PERM","mean")).reset_index()
mes.to_csv(RAIZ/"resultados"/"kpi_mensal.csv", index=False)
g = pd.Series({
 "Internações": len(d), "Permanência média (dias)": d.DIAS_PERM.mean(), "Permanência mediana (dias)": d.DIAS_PERM.median(),
 "Dias-leito ocupados": d.DIAS_PERM.sum(), "% com UTI": 100*d.uti.mean(), "Letalidade hospitalar (%)": 100*d.MORTE.mean(),
 "Custo médio (R$)": d.VAL_TOT.mean()}, name="valor")
g.to_csv(RAIZ/"resultados"/"kpi_geral.csv"); print(g.round(2).to_string())
