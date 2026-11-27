"""Preenche o template Word da Fase 2. Uso: python build_relatorio.py [usuario_github]"""
import copy, sys
import pandas as pd
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from comum import RAIZ

USUARIO = sys.argv[1] if len(sys.argv) > 1 else "iziefigueiredo"
REPO = f"https://github.com/{USUARIO}/projeto-bi"
COLAB = f"https://colab.research.google.com/github/{USUARIO}/projeto-bi/blob/main/notebooks/painel_bi.ipynb"
R = RAIZ/"resultados"; IMG = RAIZ/"docs"/"img"
kg = pd.read_csv(R/"kpi_geral.csv", index_col=0).iloc[:, 0]
pm = pd.read_csv(R/"previsao_metricas.csv", index_col=0).iloc[:, 0]
reg = pd.read_csv(R/"regressoes.csv")
br = lambda x, n=1: f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")

doc = Document(RAIZ/"fase2"/"Template - Fase 2 - Projeto em Business Intelligence e Analytics.docx")
P = doc.paragraphs
ancora = {}   # parágrafo onde o conteúdo é inserido em sequência

def novo_par(depois, texto="", negrito=False, italico=False, tam=None, just=True, cor=None):
    el = OxmlElement("w:p"); depois._element.addnext(el)
    from docx.text.paragraph import Paragraph
    p = Paragraph(el, depois._parent)
    if texto:
        r = p.add_run(texto); r.bold = negrito; r.italic = italico
        if tam: r.font.size = Pt(tam)
        if cor: r.font.color.rgb = RGBColor.from_string(cor)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if just else WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(6)
    if negrito: p.paragraph_format.keep_with_next = True
    return p

def tabela(depois, cab, linhas, larg, tam=8.5):
    t = doc.add_table(rows=1, cols=len(cab)); t.style = "Table Grid"
    for i, h in enumerate(cab):
        c = t.rows[0].cells[i]; c.text = ""; r = c.paragraphs[0].add_run(h); r.bold = True; r.font.size = Pt(tam)
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:fill"), "DCE6F1"); c._tc.get_or_add_tcPr().append(sh)
    for l in linhas:
        cels = t.add_row().cells
        for i, v in enumerate(l):
            cels[i].text = ""; cels[i].paragraphs[0].add_run(str(v)).font.size = Pt(tam)
    for row in t.rows:
        trPr = row._tr.get_or_add_trPr(); cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        for i, w in enumerate(larg):
            row.cells[i].width = Cm(w)
            for pp in row.cells[i].paragraphs: pp.paragraph_format.space_after = Pt(1); pp.paragraph_format.space_before = Pt(1)
    depois._element.addnext(t._tbl)
    fim = novo_par(depois, "")   # parágrafo vazio após a tabela, para encadear
    t._tbl.addnext(fim._element)
    return fim

def figura(depois, arq, legenda, larg=15.5):
    p = novo_par(depois, "", just=False); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.add_run().add_picture(str(IMG/arq), width=Cm(larg))
    return novo_par(p, legenda, italico=True, tam=9, just=False)

# --- cabeçalho
P[3].runs[0].text = "Nome do estudante: Isadora Ferraz e Figueiredo"
for r in P[3].runs[1:]: r.text = ""
P[4]._element.getparent().remove(P[4]._element)

# =============== 1. KPIs
p = P[6]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = ("O cliente da solução é o gestor de saúde (secretaria ou hospital) que dimensiona leitos e equipe. "
                  "As métricas respondem a uma pergunta de gestão cada uma e são recalculadas por script a partir do mesmo recorte "
                  "(internações com CID-10 V01–V89 em qualquer campo de diagnóstico, hospitais do RS, 2023–2025).")
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
linhas = [
 ["Internações", "Contagem de AIH (N_AIH) com V01–V89 em qualquer dos 11 campos de diagnóstico", "Qual é a demanda por leitos?", br(kg["Internações"], 0)],
 ["Permanência média e mediana", "DIAS_PERM (saída − internação), em dias", "Por quanto tempo o leito fica ocupado?", f"{br(kg['Permanência média (dias)'])} / {br(kg['Permanência mediana (dias)'],0)} dias"],
 ["Dias-leito ocupados", "Soma de DIAS_PERM", "Quanta capacidade foi consumida?", br(kg["Dias-leito ocupados"], 0)],
 ["% de internações com UTI", "MARCA_UTI ≠ 0", "Qual é a pressão sobre leitos críticos?", f"{br(kg['% com UTI'])}%"],
 ["Letalidade hospitalar", "Internações com MORTE = 1 ÷ total", "Qual a gravidade do conjunto?", f"{br(kg['Letalidade hospitalar (%)'])}%"],
 ["Custo médio por internação", "VAL_TOT médio (R$)", "Qual o custo por caso?", f"R$ {br(kg['Custo médio (R$)'],0)}"],
 ["Profissionais por mil habitantes", "CPFs distintos no CNES-PF (dez/2024) por CBO (225* médicos, 2235* enfermeiros, 3222* técnicos de enfermagem) ÷ população IBGE 2024", "A oferta de equipe se associa à permanência?", "Média municipal: 4,4 médicos; 1,8 enfermeiros; 4,5 técnicos"],
 ["Efeito ajustado da equipe (Analytics)", "Coeficiente de regressão OLS de log(1 + dias) por +1 profissional/mil hab., com porte do município e UTI, EP agrupados por município", "A associação resiste ao controle de gravidade e porte?", "Técnicos: −3,4% (p = 0,018); médicos e enfermeiros: sem efeito"],
 ["Viés da previsão de dias-leito (Analytics)", "(previsto − observado) ÷ observado, treino 2023–24, teste 2025", "Dá para planejar leitos com a previsão?", f"{br(pm['viés modelo (%)'])}% (mediana: {br(pm['viés mediana (%)'])}%)"],
]
fim = tabela(p, ["KPI", "Como é medido", "Pergunta de gestão", "Valor (RS, 2023–25)"], linhas, [3.2, 6.2, 3.8, 3.2])
fim = novo_par(fim, "Os KPIs descritivos alimentam os painéis 1 a 3; os dois últimos são produzidos pelas análises dos painéis 4 e 5. "
               "A permanência é analisada em escala logarítmica por ser muito assimétrica (média 6,8 dias, mediana 4).")

# =============== 2. Arquitetura
p = P[8]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = ("Plataforma escolhida: Google Colab (Python 3.12 e Plotly), com o código versionado no GitHub. A escolha prioriza a reprodutibilidade: "
                  "quem abre o notebook executa o mesmo pipeline sobre o recorte publicado e obtém os mesmos números, sem licença de ferramenta.")
fim = novo_par(p, "Pipeline por fases", negrito=True, just=False)
fases = [
 ("1. Coleta.", "Internações do SIH/SUS no banco analítico DuckDB da iniciação científica (DAVINT/PUCRS); profissionais do CNES-PF (parquet bruto, competência dez/2024); população municipal estimada pelo IBGE (API SIDRA, tabela 6579)."),
 ("2. Limpeza e armazenamento.", "extrair_recorte.py seleciona V01–V89 em qualquer diagnóstico, liga cada internação ao município do hospital, conta CPFs distintos por categoria profissional e grava um único parquet. qualidade_kpis.py verifica duplicados, nulos, permanências negativas ou acima de 90 dias, datas inconsistentes e municípios sem população."),
 ("3. Processamento e Analytics.", "analise.py ajusta as regressões das hipóteses H1–H3 (OLS, EP robustos agrupados por município) e um modelo de gradient boosting que prevê a permanência por internação, convertida em dias-leito."),
 ("4. Apresentação.", "paineis.py gera os painéis interativos em Plotly; o notebook do Colab os exibe em sequência com a leitura dos resultados."),
]
for t, x in fases:
    fim = novo_par(fim, "", just=True); r = fim.add_run(t + " "); r.bold = True; fim.add_run(x)
fim = novo_par(fim, "Repositórios e dependências", negrito=True, just=False)
fim = novo_par(fim, "O banco DuckDB completo (cerca de 30 GB) fica local e não é versionado; o GitHub contém o recorte em parquet, os scripts, os resultados e o notebook. "
               "Dependências fixadas em requirements.txt: duckdb, pandas, pyarrow, statsmodels, scikit-learn e plotly. "
               "Observação: o cadastro de profissionais (CNES-PF) é lido do parquet bruto, e não do banco DuckDB, onde ele ainda não foi integrado.")
fim = novo_par(fim, "Diagrama de componentes", negrito=True, just=False)
P[9]._element.getparent().remove(P[9]._element)
fim = figura(fim, "diagrama.png", "Figura 1. Componentes e fluxo de dados da solução.", 16)

# =============== 3. Solução
p = P[11]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = "A solução responde à pergunta de negócio da Fase 1: a oferta municipal de médicos, enfermeiros e técnicos de enfermagem por mil habitantes está associada à permanência das internações por acidente de transporte no RS entre 2023 e 2025? O recorte tem 13.813 internações, 91 municípios e 106 hospitais."
for i in (12, 13, 14):
    q = P[i]; [setattr(r, "text", "") for r in q.runs]
P[12].runs[0].text = "• Código fonte de preparação, coleta, limpeza e processamento de dados: pasta src/ do repositório (extrair_recorte.py, qualidade_kpis.py, analise.py, paineis.py)."
P[13].runs[0].text = "• Dashboards publicados no Google Colab: notebooks/painel_bi.ipynb, com os painéis interativos (link abaixo)."
P[14].runs[0].text = "• Documentação do código: README.md do repositório, com arquitetura, reprodução, KPIs, resultados e limitações."
pl = P[15]; [setattr(r, "text", "") for r in pl.runs]
pl.runs[0].text = f"Repositório: {REPO}"
fim = novo_par(pl, f"Notebook e dashboards (Colab): {COLAB}", just=False)

fim = novo_par(fim, "3.1 Dicionário de dados do recorte (dados/internacoes_recorte.parquet)", negrito=True, just=False)
dic = [
 ["N_AIH, CNES", "Identificador da internação (AIH) e do hospital", "SIH/SUS"],
 ["cod6_hosp, municipio", "Município do hospital (código IBGE de 6 dígitos e nome)", "SIH + tabela municípios"],
 ["DT_INTER, DT_SAIDA, ano, mes", "Datas de internação e saída; ano e mês da internação", "SIH/SUS"],
 ["DIAS_PERM", "Permanência em dias (desfecho; analisada como log(1 + dias))", "SIH/SUS"],
 ["IDADE, SEXO, CAR_INT", "Idade em anos; sexo (1 masc., 3 fem.); caráter (1 eletivo, 2 urgência, outros)", "SIH/SUS"],
 ["uti, MORTE", "Uso de UTI (MARCA_UTI ≠ 0); óbito na internação", "SIH/SUS"],
 ["DIAG_PRINC, lesao_grupo", "CID-10 principal e sua letra (S, T ou outras)", "SIH/SUS"],
 ["VAL_TOT", "Valor total da internação (R$)", "SIH/SUS"],
 ["pop", "População residente estimada em 2024", "IBGE/SIDRA"],
 ["medicos, enfermeiros, tecnicos_enf", "Profissionais distintos (CPF) no município, dez/2024", "CNES-PF"],
 ["*_1000", "Profissionais por mil habitantes (cada categoria)", "Derivada"],
 ["h_medicos, h_enfermeiros, h_tecnicos_enf", "Profissionais distintos no hospital que atendeu o caso", "CNES-PF"],
]
fim = tabela(fim, ["Campo", "Descrição", "Origem"], dic, [5, 8.4, 3.0])

fim = novo_par(fim, "3.2 Análise dos dashboards", negrito=True, just=False)
fim = novo_par(fim, "Painel 1 — Visão geral.", negrito=True, just=False)
fim = figura(fim, "tendencia.png", "Figura 2. Internações por mês e permanência média (Painel 1).", 13)
fim = novo_par(fim, "As internações crescem de 4.410 (2023) para 4.547 (2024) e 4.856 (2025), cerca de 10% em dois anos, o que eleva a demanda por leitos. "
               "A permanência média vai de 6,9 para 7,2 e depois 6,3 dias, mas a queda de 2025 se concentra a partir de meados do ano. "
               "Isso é compatível com internações longas ainda não fechadas no SIH nos meses mais recentes e, por isso, não deve ser lido como melhora assistencial. "
               "Em 2025, os dias-leito (30.493) ficam abaixo dos de 2024 (32.643) mesmo com mais internações, pelo mesmo motivo.")
fim = novo_par(fim, "Painel 2 — Equipe de saúde × permanência.", negrito=True, just=False)
fim = figura(fim, "dispersao.png", "Figura 3. Técnicos de enfermagem por mil habitantes × permanência média, municípios com ao menos 20 internações (Painel 2).", 12.5)
fim = novo_par(fim, "Só 29 dos 91 municípios têm 20 internações ou mais; os demais têm médias instáveis e ficam fora do gráfico. Porto Alegre concentra 50,3% das internações, "
               "com 8,2 dias de permanência e 13,3 técnicos por mil habitantes, contra 5,4 dias no restante do estado. Santa Rosa (3,1 dias) e Torres (3,6) têm permanência curta com oferta intermediária. "
               "A correlação de Spearman entre equipe e permanência por município é fraca (técnicos 0,22; enfermeiros 0,08; médicos 0,08). O gráfico sugere associação positiva, mas ela é dominada por Porto Alegre e não ajusta a gravidade.")
fim = novo_par(fim, "Painel 3 — Perfil das internações.", negrito=True, just=False)
fim = figura(fim, "perfil.png", "Figura 4. Permanência média por faixa etária, uso de UTI e caráter da internação (Painel 3).", 16)
fim = novo_par(fim, "A permanência cresce com a idade, de 4,6 dias (0–14 anos) a 8,2 (75 anos ou mais). Quem usa UTI (15,7% dos casos) fica 11,4 dias, quase o dobro dos 5,9 dias dos demais. "
               "Internações de urgência (86% do total) duram 7,3 dias, contra 4,0 das eletivas. Homens são 75,6% das internações, com 6,9 dias contra 6,5 das mulheres. "
               "Os 418 casos com diagnóstico principal fora dos capítulos S e T (outros capítulos do CID-10) têm a maior média, 9,5 dias. "
               "Gravidade, idade e UTI explicam muito mais da permanência do que qualquer indicador de equipe, e é isso que torna o ajuste necessário.")
fim = novo_par(fim, "Painel 4 — Regressões e hipóteses.", negrito=True, just=False)
fim = figura(fim, "regressoes.png", "Figura 5. Variação % da permanência por +1 profissional/mil hab., sem e com controle de porte e UTI (Painel 4).", 13)
def cel(cen, cat, esp):
    w = reg[(reg.cenario == cen) & (reg.categoria == cat) & (reg.especificacao == esp)].iloc[0]
    pv = "<0,001" if w.p < 0.001 else br(w.p, 3)
    return f"{w.efeito_pct:+.1f}% (p = {pv})".replace(".", ",")
lin = [[c, cel("Principal", c, "Sem controle de porte/UTI"), cel("Principal", c, "Com porte e UTI"), cel("Sem Porto Alegre", c, "Com porte e UTI")] for c in ["Médicos", "Enfermeiros", "Técnicos de enfermagem"]]
fim = tabela(fim, ["Categoria (+1 por mil hab.)", "Sem controle de porte/UTI", "Com porte e UTI", "Com controles, sem Porto Alegre"], lin, [4.4, 4.0, 4.0, 4.0])
fim = novo_par(fim, "Tabela 1. Efeito sobre a permanência (OLS em log(1 + dias), erros-padrão agrupados por município).", italico=True, tam=9, just=False)
fim = novo_par(fim, "H3 é sustentada: sem ajuste, médicos, enfermeiros e técnicos aparecem associados a permanência maior (de +3% a +14%), o que reflete municípios grandes que recebem casos graves; "
               "com porte e UTI, as associações de médicos e enfermeiros desaparecem. H1 é apenas parcialmente sustentada: técnicos de enfermagem mostram permanência menor (−3,4%, p = 0,018), estável sem Porto Alegre, mas enfermeiros não. "
               "H2 não é sustentada: médicos não têm associação ajustada. Há duas ressalvas. A UTI mede gravidade, mas também pode ser consequência do cuidado, e controlá-la pode viesar a estimativa. "
               "E na análise complementar por hospital (log do nº de profissionais) a associação segue positiva, por confusão com a complexidade do serviço.")
fim = novo_par(fim, "Painel 5 — Previsão de dias-leito.", negrito=True, just=False)
fim = figura(fim, "previsao.png", "Figura 6. Dias-leito de 2025: observado e previsto por diferentes modelos (Painel 5).", 10.5)

fim = novo_par(fim, "3.3 Análise preditiva", negrito=True, just=False)
fim = novo_par(fim, f"Um modelo de gradient boosting foi treinado com as internações de 2023 e 2024 e testado nas de 2025. Usa apenas variáveis conhecidas na admissão (idade, sexo, caráter, grupo CID, mês e a oferta de profissionais e a população do município); UTI e óbito ficam de fora por só se conhecerem durante a internação. "
               f"Previu {br(pm['dias-leito previstos (modelo)'],0)} dias-leito para 2025, contra {br(pm['dias-leito reais 2025'],0)} observados (viés de {br(pm['viés modelo (%)'])}%); a mediana do treino prevê {br(pm['dias-leito previstos (mediana)'],0)} (viés de {br(pm['viés mediana (%)'])}%). "
               f"Por internação, porém, o erro absoluto médio do modelo é {br(pm['MAE modelo (dias)'],2)} dias, pior que o da mediana ({br(pm['MAE mediana (dias)'],2)}), com R² de 0,04. "
               "O modelo serve, portanto, ao planejamento agregado de leitos e não ao prognóstico de um paciente. Como o SIH de 2025 está incompleto no fim do ano, o observado de 2025 ainda tende a crescer, e o viés real é provavelmente menor.")
fim = novo_par(fim, "3.4 Recomendações e limitações", negrito=True, just=False)
fim = novo_par(fim, "Para a gestão: (i) o monitoramento de leitos deve priorizar o volume de urgências, idosos e uso de UTI, que concentram a permanência; (ii) a oferta municipal de profissionais, isoladamente, não explica a permanência, e a associação dos técnicos de enfermagem merece investigação com dados por hospital; "
               "(iii) a previsão agregada de dias-leito é utilizável para dimensionar a capacidade, com viés de cerca de +9% no total. "
               "Limitações: a análise é associativa e não causal; a equipe é medida por município, em um único mês (dez/2024), e aplicada a 2023–2025; o cadastro conta vínculos, e não jornada; Porto Alegre pesa 50% da amostra; óbitos truncam a permanência (cenário sem óbitos no repositório, com resultado equivalente); e os dados de 2025 estão incompletos.")

for i in (6, 8, 11, 12, 13, 14, 15):
    pass
for pp in (P[6], P[8], P[11], P[12], P[13], P[14], P[15]):
    for r in pp.runs: r.font.color.rgb = RGBColor(0, 0, 0); r.italic = False
for i in (5, 7, 10): P[i].paragraph_format.keep_with_next = True
saida = RAIZ/"docs"/"Relatorio_Fase2.docx"; doc.save(saida); print(saida)
