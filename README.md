# Internações por acidente de transporte no RS × equipe de saúde

Projeto de BI e Analytics (PUCRS). **Pergunta:** a oferta de médicos, enfermeiros e técnicos e auxiliares de enfermagem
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
cd src
CNES_PF="/caminho/PFRS2412.parquet/*.parquet" ../.venv/bin/python extrair_recorte.py   # exige os bancos locais (não versionados)
../.venv/bin/python qualidade_kpis.py && ../.venv/bin/python analise.py && ../.venv/bin/python previsao.py && ../.venv/bin/python paineis.py
```
A partir do parquet em `dados/`, só os quatro últimos comandos são necessários. Para regerar figuras, relatório, apresentação e notebook: `figuras.py`, `build_relatorio.py`, `build_apresentacao.py` e `build_notebook.py` (exigem matplotlib, python-docx, python-pptx e nbformat, e os templates da disciplina em `fase2/`).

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

## Hipóteses e critério
- **H1:** municípios com mais profissionais de enfermagem (enfermeiros e técnicos e auxiliares) por mil habitantes têm internações mais curtas.
- **H2:** municípios com mais médicos por mil habitantes têm internações mais curtas.
- **H3:** a associação bruta entre oferta de profissionais e permanência é explicada, ao menos em parte, pelo porte do município e pela gravidade dos casos.

**Critério:** OLS de log(1 + dias) com controles de perfil, erros agrupados por município, α = 5% com Bonferroni para 3 categorias. H1/H2 sustentadas se o efeito ajustado por porte e UTI é negativo com p corrigido < 0,05 e mantém o sinal sem Porto Alegre; sustentação fraca se só passa antes da correção. H3 sustentada para um fator se o efeito bruto significativo perde a significância ou inverte o sinal ao incluir só esse fator.

## Resultados
Regressão OLS de log(1 + dias) por internação, erros-padrão agrupados por município. Variação % de (1 + dias de permanência) por **+1 profissional/mil hab.** (`resultados/regressoes.csv`):

| Categoria | Sem controle | Só UTI | Só porte | Porte e UTI | Porte e UTI, sem Porto Alegre |
|---|---|---|---|---|---|
| Médicos | +4,3% | +4,0% | −2,0% (p=0,30) | −1,6% (p=0,44) | −1,1% (p=0,61) |
| Enfermeiros | +13,5% | +12,7% | −4,5% (p=0,50) | −3,0% (p=0,68) | −0,4% (p=0,96) |
| Técnicos e auxiliares de enfermagem | +3,2% | +2,9% | −3,8% (p=0,004) | −3,4% (p=0,018) | −3,6% (p<0,001) |

- **H3 vale para o porte:** o sinal inverte ao controlar o porte. Controlar só a UTI não remove a associação, o que não descarta outras dimensões de gravidade não medidas. Sem Porto Alegre (50% das internações), a associação bruta desaparece nas três categorias.
- **H1 tem sustentação fraca:** só técnicos e auxiliares seguem negativos após o ajuste, mas o p corrigido por Bonferroni (3 categorias) é 0,053 e, com as três categorias no mesmo modelo, a estimativa muda (técnicos −6,9%; enfermeiros +16,7%, p=0,085; ofertas correlacionadas, r=0,75). Ver `modelo_conjunto.csv`.
- **H2 não sustentada:** médicos sem associação ajustada.
- Poder explicativo (R² do log da permanência): equipe sozinha 0,056; UTI 0,069; perfil e UTI 0,148; com a equipe, 0,171 (`r2_blocos.csv`).
- A análise por hospital (log de profissionais, sem controle de porte do hospital) é positiva e significativa para enfermeiros e técnicos.

**Previsão mensal** (`src/previsao.py`, `resultados/previsao_*.csv`): total mensal de internações e dias-leito do RS. Treino jan/2023–dez/2024; teste só em meses completos, jan–jun/2025 (a partir de jul/2025 a permanência registrada cai, o que sugere AIHs ainda não processadas). Dias-leito do mês = permanência das internações iniciadas no mês, uma aproximação da ocupação. Modelo: tendência linear + sazonalidade mensal, comparado com a média de 2024 e o mesmo mês do ano anterior.

| Série | Modelo | Média de 2024 | Mesmo mês de 2024 |
|---|---|---|---|
| Internações (MAPE) | 6,2% | 7,2% | 12,1% |
| Dias-leito (MAPE) | 8,9% | 8,0% | 10,6% |

Em internações o modelo supera os dois palpites; em dias-leito, não supera a média de 2024, que fica como referência (cerca de 93 leitos ocupados por dia nos últimos 12 meses completos). Projeção jul–dez/2025: cerca de 2.511 internações.

## Limitações
- Associação, não causalidade. UTI é indicador de gravidade e pode ser mediador: o ajuste por UTI pode viés a estimativa.
- Equipe medida por município, em um único mês (dez/2024), aplicada a 2023–2025; conta vínculos cadastrados, não jornada.
- Porto Alegre concentra 50% das internações; os resultados mudam sem ela, por isso são reportados nos dois cenários.
- 2025 provavelmente incompleto a partir de julho (a previsão é testada só em jan–jun/2025); óbitos truncam a permanência (cenário sem óbitos em `regressoes.csv`).

## Privacidade (LGPD)
O recorte vem dos arquivos RD do SIH/SUS, publicados pelo DATASUS como dados abertos sem identificadores diretos (sem nome, CPF, endereço ou Cartão SUS). O recorte tem menos campos que a fonte (sem CEP nem município de residência). O CPF do CNES-PF é usado só no processamento local, para contar profissionais distintos, e não aparece no recorte. Dados por internação com datas, idade, sexo e hospital ainda podem permitir identificação indireta em situações específicas; reduzir datas a ano e mês e idade a faixas bastaria para as análises e é o próximo passo recomendado.
