# Internações por acidente de transporte no RS × equipe de saúde

Projeto de BI e Analytics (PUCRS). **Pergunta:** a oferta de médicos, enfermeiros e técnicos de enfermagem
está associada à permanência das internações por acidente de transporte (CID V01–V89) no RS, 2023–2025?

[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/iziefigueiredo/projeto-bi/blob/main/notebooks/painel_bi.ipynb)

Plataforma: **Google Colab** (Python + Plotly). Diagrama de componentes: `docs/img/diagrama.png`.

## Arquitetura
`SIH/SUS (RD) + CNES-PF (dez/2024) + população IBGE 2024` → banco DuckDB (IC, DAVINT/PUCRS) → `src/extrair_recorte.py`
→ `dados/internacoes_recorte.parquet` → `src/qualidade_kpis.py`, `src/analise.py` → `src/paineis.py` → `dashboards/painel.html`

> O cadastro de profissionais (CNES-PF) **não está** no banco DuckDB: é lido do parquet bruto. A Fase 1 o descrevia como integrado.

## Estrutura
`dados/` recorte em parquet · `src/` pipeline (extração, qualidade e KPIs, análise, painéis, figuras) · `resultados/` saídas em CSV · `dashboards/painel.html` painéis · `notebooks/painel_bi.ipynb` notebook do Colab · `docs/` relatório, apresentação e figuras

## Reprodução
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
cd src && ../.venv/bin/python extrair_recorte.py   # exige os bancos locais (não versionados)
../.venv/bin/python qualidade_kpis.py && ../.venv/bin/python analise.py && ../.venv/bin/python paineis.py
```
A partir do parquet em `dados/`, só os três últimos comandos são necessários.

## KPIs (`resultados/kpi_*.csv`)
| KPI | Medida |
|---|---|
| Internações | contagem de AIH com V01–V89 em qualquer diagnóstico, hospital do RS |
| Permanência média / mediana | `DIAS_PERM`, dias |
| Dias-leito ocupados | soma de `DIAS_PERM` |
| % com UTI | `MARCA_UTI ≠ 0` |
| Letalidade hospitalar | `MORTE = 1` |
| Profissionais por mil hab. | CPFs distintos no CNES-PF dez/2024 (CBO 225* médicos, 2235* enfermeiros, 3222* técnicos) ÷ população IBGE 2024 |

Recorte: **13.813 internações, 91 municípios, 106 hospitais**; permanência média 6,8 dias (mediana 4); 15,7% com UTI; letalidade 2,2%.
Controles de qualidade (`resultados/qualidade.csv`): sem duplicados, nulos ou permanências negativas; 5 casos > 90 dias mantidos.

## Resultados
Regressão OLS de log(1+dias) por internação, EP robustos agrupados por município. Efeito de **+1 profissional/mil hab.** (`resultados/regressoes.csv`):

| Categoria | Sem controle de porte/UTI | Com porte e UTI | Com controles, sem Porto Alegre |
|---|---|---|---|
| Médicos | +4,3% (p=0,007) | −1,6% (p=0,44) | −1,1% (p=0,61) |
| Enfermeiros | +13,5% (p=0,001) | −3,0% (p=0,68) | −0,4% (p=0,96) |
| Técnicos de enfermagem | +3,2% (p=0,002) | −3,4% (p=0,018) | −3,6% (p<0,001) |

- **H1** só parcialmente sustentada: apenas técnicos de enfermagem mostram permanência menor, de forma estável. Enfermeiros, não.
- **H2** não sustentada: médicos sem associação após ajuste.
- **H3** sustentada: as associações brutas são **positivas** e somem com porte e UTI. Municípios maiores concentram equipe e casos graves.
- A análise por hospital (log de profissionais) segue positiva e significativa (confusão por complexidade: hospitais maiores recebem casos graves).

**Previsão** (treino 2023–24, teste 2025, sem UTI nem óbito): acerta o total de dias-leito (viés +9%, contra −36% da mediana),
mas **não supera a mediana por internação** (MAE 4,82 vs 4,45 dias; R² 0,04). Serve a planejamento agregado, não ao caso individual.

## Limitações
- Associação, não causalidade. UTI é indicador de gravidade e pode ser mediador: o ajuste por UTI pode viés a estimativa.
- Equipe medida por município, em um único mês (dez/2024), aplicada a 2023–2025; conta vínculos cadastrados, não jornada.
- Porto Alegre concentra 50% das internações; os resultados mudam sem ela, por isso são reportados nos dois cenários.
- 2025 incompleto no fim do ano; óbitos truncam a permanência (cenário sem óbitos em `regressoes.csv`).
