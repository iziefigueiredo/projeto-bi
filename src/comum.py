from pathlib import Path
import numpy as np, pandas as pd
RAIZ = Path(__file__).resolve().parents[1]
def carregar():
    d = pd.read_parquet(RAIZ / "dados" / "internacoes_recorte.parquet")
    d["y"] = np.log1p(d["DIAS_PERM"])
    d["faixa"] = pd.cut(d["IDADE"], [-1, 14, 29, 44, 59, 74, 200],
                        labels=["0-14", "15-29", "30-44", "45-59", "60-74", "75+"]).astype(str)
    d["lesao"] = d["lesao_grupo"].where(d["lesao_grupo"].isin(["S", "T"]), "outras")
    d["log_pop"] = np.log(d["pop"])
    d["mes_ano"] = pd.to_datetime(d["DT_INTER"]).dt.to_period("M").dt.to_timestamp()
    return d
