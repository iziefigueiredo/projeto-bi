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
pm = pd.read_csv(R/"previsao_metricas.csv").set_index(["serie", "metodo"])
pj = pd.read_csv(R/"previsao_projecao.csv", parse_dates=["mes_ano"])
MOD = "Tendência + sazonalidade (modelo)"
mape = lambda serie, metodo=MOD: pm.loc[(serie, metodo), "MAPE (%)"]
vies = lambda serie, metodo=MOD: pm.loc[(serie, metodo), "viés do total (%)"]
reg = pd.read_csv(R/"regressoes.csv")
sg = lambda x: f"{x:+.1f}".replace(".", ",").replace("-", "−")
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

def hiperlink(par, texto, url):
    rid = doc.part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    rr = OxmlElement("w:r"); pr_ = OxmlElement("w:rPr"); c = OxmlElement("w:color"); c.set(qn("w:val"), "1A55C0"); u = OxmlElement("w:u"); u.set(qn("w:val"), "single")
    pr_.append(c); pr_.append(u); rr.append(pr_); t = OxmlElement("w:t"); t.text = texto; rr.append(t); h.append(rr); par._element.append(h)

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
r2 = pd.read_csv(R/"r2_blocos.csv", index_col=0).iloc[:, 0]
p = P[6]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = ("Os indicadores respondem à pergunta da Fase 1 e apoiam o dimensionamento de leitos por gestores de saúde. "
                  "Todos saem do mesmo recorte (CID-10 V01–V89 em qualquer campo de diagnóstico, hospitais do RS, 2023–2025) e são recalculados por script.")
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
linhas = [
 ["Internações", "Contagem de AIH (N_AIH) com V01–V89 em qualquer dos 11 campos de diagnóstico", "Qual é a demanda?", br(kg["Internações"], 0)],
 ["Permanência média e mediana", "DIAS_PERM (saída − internação), em dias", "Por quanto tempo o leito é ocupado?", f"{br(kg['Permanência média (dias)'])} / {br(kg['Permanência mediana (dias)'],0)} dias"],
 ["Dias-leito ocupados", "Soma de DIAS_PERM", "Quanta capacidade foi consumida?", br(kg["Dias-leito ocupados"], 0)],
 ["% com UTI", "MARCA_UTI ≠ 0", "Qual a pressão sobre leitos críticos?", f"{br(kg['% com UTI'])}%"],
 ["Letalidade hospitalar", "MORTE = 1 ÷ internações", "Qual a gravidade do conjunto?", f"{br(kg['Letalidade hospitalar (%)'])}%"],
 ["Profissionais por mil hab.", "CPFs distintos no CNES-PF de dez/2024 por CBO (225* médicos; 2235* enfermeiros; 3222* técnicos e auxiliares de enfermagem) ÷ população IBGE 2024", "A oferta de equipe se associa à permanência?", "Média dos 91 municípios: 4,4 médicos; 1,8 enfermeiros; 4,5 técnicos e auxiliares"],
 ["Efeito ajustado da equipe", "Variação % de (1 + dias de permanência) por +1 profissional/mil hab. (OLS em log(1 + dias), com porte do município e UTI, erros-padrão agrupados por município)", "A associação resiste ao ajuste?", "Técnicos e auxiliares −3,4% (p = 0,018; Bonferroni 0,053); médicos e enfermeiros sem efeito"],
 ["Erro da previsão mensal", "MAPE: média de |previsto − observado| ÷ observado nos meses de teste (jan–jun/2025), com treino em jan/2023–dez/2024", "Dá para antecipar a demanda de leitos?", f"Internações {br(mape('Internações'))}% (média de 2024: {br(mape('Internações', 'Média de 2024'))}%); dias-leito {br(mape('Dias-leito'))}% (média de 2024: {br(mape('Dias-leito', 'Média de 2024'))}%)"],
]
fim = tabela(p, ["KPI", "Como é medido", "Pergunta de gestão", "Valor (RS, 2023–25)"], linhas, [3.2, 6.4, 3.6, 3.2])
fim = novo_par(fim, "A permanência é analisada em log(1 + dias) porque a distribuição é assimétrica (média 6,8; mediana 4; máximo 128 dias).")

# =============== 2. Arquitetura
p = P[8]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = "Plataforma: Google Colab (Python 3.12, Plotly), com código, dados e notebook no GitHub. O pipeline tem quatro fases:"
fases = [
 ("Coleta.", "Internações do SIH/SUS no banco DuckDB da iniciação científica (DAVINT/PUCRS); profissionais do CNES-PF (parquet bruto, competência dez/2024); população estimada do IBGE (API SIDRA, tabela 6579)."),
 ("Limpeza e armazenamento.", "extrair_recorte.py filtra V01–V89, associa cada internação ao município do hospital, conta CPFs distintos por categoria e grava um parquet. qualidade_kpis.py verifica duplicados, nulos, permanências negativas ou acima de 90 dias, datas inconsistentes e municípios sem população."),
 ("Analytics.", "analise.py ajusta as regressões que testam H1–H3; previsao.py prevê o total mensal de internações e de dias-leito do estado."),
 ("Apresentação.", "paineis.py gera os painéis em Plotly, exibidos pelo notebook do Colab."),
]
fim = p
for t, x in fases:
    fim = novo_par(fim, "", just=True); r = fim.add_run(t + " "); r.bold = True; fim.add_run(x)
fim = novo_par(fim, "O banco DuckDB completo (cerca de 30 GB) não é versionado; o GitHub contém o recorte em parquet (424 KB), os scripts, os resultados e o notebook. "
               "Dependências fixadas em requirements.txt: duckdb, pandas, pyarrow, statsmodels, scikit-learn e plotly. "
               "O CNES-PF é lido do parquet bruto e não está integrado ao banco DuckDB, ao contrário do que a Fase 1 descrevia.")
P[9]._element.getparent().remove(P[9]._element)
fim = figura(fim, "diagrama.png", "Figura 1. Componentes e fluxo de dados.", 15.5)

# =============== 3. Solução
p = P[11]; [setattr(r, "text", "") for r in p.runs]
p.runs[0].text = "O recorte tem 13.813 internações, 91 municípios e 106 hospitais."
P[12].runs[0].text = "• Código de coleta, limpeza e processamento: src/ (extrair_recorte.py, qualidade_kpis.py, analise.py, previsao.py, paineis.py)."
for i in (12, 13, 14):
    q = P[i]
    for r in q.runs[1:]: r.text = ""
P[13].runs[0].text = "• Dashboards: notebooks/painel_bi.ipynb (Google Colab) e dashboards/painel.html."
P[14].runs[0].text = "• Documentação: README.md (arquitetura, reprodução, KPIs, resultados e limitações)."
pl = P[15]; [setattr(r, "text", "") for r in pl.runs]
pl.runs[0].text = "Repositório: "; hiperlink(pl, REPO, REPO)
fim = novo_par(pl, "Dashboards (Colab): ", just=False); hiperlink(fim, COLAB, COLAB)

fim = novo_par(fim, "3.1 Dicionário de dados (dados/internacoes_recorte.parquet)", negrito=True, just=False)
dic = [
 ["N_AIH, CNES", "Identificador da internação e do hospital", "SIH/SUS"],
 ["cod6_hosp, municipio", "Município do hospital (código IBGE de 6 dígitos, nome)", "SIH + municípios"],
 ["DT_INTER, DT_SAIDA, ano, mes", "Datas de internação e saída; ano e mês da internação", "SIH/SUS"],
 ["DIAS_PERM", "Permanência em dias (desfecho)", "SIH/SUS"],
 ["IDADE, SEXO, CAR_INT", "Idade; sexo (1 masc., 3 fem.); caráter (1 eletivo, 2 urgência, outros)", "SIH/SUS"],
 ["uti, MORTE", "Uso de UTI (MARCA_UTI ≠ 0, inclui 'mais de um tipo' e 'UTI doador', 5 casos); óbito na internação", "SIH/SUS"],
 ["DIAG_PRINC, lesao_grupo", "CID-10 principal e sua letra (S, T ou outras)", "SIH/SUS"],
 ["VAL_TOT", "Valor total da internação (R$)", "SIH/SUS"],
 ["pop", "População residente estimada, 2024", "IBGE"],
 ["medicos, enfermeiros, tecnicos_enf", "Profissionais distintos (CPF) no município, dez/2024; tecnicos_enf = CBO 3222 (técnicos e auxiliares, inclui atenção básica)", "CNES-PF"],
 ["medicos_1000, enfermeiros_1000, tecnicos_enf_1000", "Profissionais por mil habitantes", "Derivada"],
 ["h_medicos, h_enfermeiros, h_tecnicos_enf", "Profissionais distintos no hospital da internação", "CNES-PF"],
]
fim = tabela(fim, ["Campo", "Descrição", "Origem"], dic, [5.6, 8.0, 2.8])

fim = novo_par(fim, "3.2 Hipóteses e critério de decisão", negrito=True, just=False)
fim = novo_par(fim, "As três hipóteses vêm da Fase 1 e são testadas com as regressões do Painel 4:")
for t, x in [("H1.", "Municípios com mais profissionais de enfermagem (enfermeiros e técnicos e auxiliares de enfermagem) por mil habitantes têm internações por acidente de transporte mais curtas."),
             ("H2.", "Municípios com mais médicos por mil habitantes têm internações mais curtas."),
             ("H3.", "A associação bruta entre a oferta de profissionais e a permanência é explicada, ao menos em parte, pelo porte do município e pela gravidade dos casos, já que os municípios maiores concentram hospitais de referência e casos mais graves.")]:
    fim = novo_par(fim, ""); r = fim.add_run(t + " "); r.bold = True; fim.add_run(x)
fim = novo_par(fim, "Critério. Cada categoria profissional entra em uma regressão OLS de log(1 + dias), com controles de perfil (faixa etária, sexo, caráter da internação, grupo CID e ano) e erros-padrão agrupados por município. "
               "Como o desfecho é log(1 + dias), o efeito é a variação % de (1 + dias de permanência) para +1 profissional por mil habitantes; para as permanências típicas (mediana de 4 dias), ele aproxima a variação da permanência, mas não é igual a ela. Neste relatório, “efeito sobre a permanência” se refere sempre a essa medida. O nível de significância é 5%, com correção de Bonferroni para as três categorias (p corrigido = 3 × p).")
for t, x in [("H1 e H2:", "sustentada se o efeito ajustado por porte e UTI é negativo, com p corrigido < 0,05, e mantém o sinal sem Porto Alegre; sustentação fraca se é negativo com p < 0,05 apenas antes da correção; não sustentada nos demais casos. Em H1, enfermeiros e técnicos e auxiliares são avaliados separadamente."),
             ("H3:", "sustentada para um fator se o efeito bruto (sem controle) é significativo e, ao incluir apenas esse fator, perde a significância ou inverte o sinal. Porte (log da população) e gravidade (uso de UTI) são avaliados separadamente.")]:
    fim = novo_par(fim, ""); r = fim.add_run(t + " "); r.bold = True; fim.add_run(x)

fim = novo_par(fim, "3.3 Análise dos dashboards", negrito=True, just=False)
fim = novo_par(fim, "Painel 1 — Visão geral", negrito=True, just=False)
fim = figura(fim, "tendencia.png", "Figura 2. Internações e permanência média por mês.", 12)
fim = novo_par(fim, "As internações passam de 4.410 (2023) para 4.547 (2024) e 4.856 (2025), alta de 10%. A permanência média é 6,9, 7,2 e 6,3 dias, e a queda de 2025 vem do segundo semestre. "
               "Como a Fase 1 já registra que o fim de 2025 está incompleto, a queda pode refletir dados ainda não consolidados e não deve ser lida como melhora assistencial. "
               "Por isso os dias-leito de 2025 (30.493) ficam abaixo dos de 2024 (32.643) mesmo com mais internações.")
fim = novo_par(fim, "Painel 2 — Equipe × permanência", negrito=True, just=False)
fim = figura(fim, "dispersao.png", "Figura 3. Técnicos e auxiliares de enfermagem por mil hab. × permanência média, municípios com ≥ 20 internações (29 de 91).", 11)
fim = novo_par(fim, "Porto Alegre concentra 50,3% das internações, com permanência de 8,2 dias (5,4 no restante do estado) e a maior oferta (13,3 técnicos por mil hab.). "
               "Santa Rosa (7,5 técnicos e auxiliares) e Torres (5,4) têm 3,1 e 3,6 dias. Entre os 91 municípios, a correlação de Spearman entre a oferta e a permanência é fraca (técnicos e auxiliares 0,22; enfermeiros 0,08; médicos 0,08). "
               "Sem Porto Alegre, a associação bruta desaparece nas três categorias (de −0,1% a +8,1%; p ≥ 0,47). O gráfico mostra associação sem ajuste por gravidade e não permite inferir efeito da equipe.")
fim = novo_par(fim, "Painel 3 — Perfil das internações", negrito=True, just=False)
fim = figura(fim, "perfil.png", "Figura 4. Permanência média por faixa etária, uso de UTI e caráter da internação.", 15)
fim = novo_par(fim, f"A permanência cresce com a idade (4,6 dias até 14 anos; 8,2 aos 75 ou mais) e é de 11,4 dias com UTI (15,7% dos casos) contra 5,9 sem UTI. Urgências (86% dos casos) duram 7,3 dias; eletivas, 4,0. "
               f"Em R² do modelo de log(1 + dias): a equipe municipal sozinha explica {br(r2['Equipe municipal (3 categorias)'],3)}; a UTI, {br(r2['UTI'],3)}; perfil e UTI juntos, {br(r2['Perfil + UTI'],3)}; com a equipe, {br(r2['Perfil + UTI + equipe'],3)}. "
               "A equipe acrescenta 2,3 pontos percentuais, e cerca de 83% da variação não é explicada por nenhuma variável disponível.")
fim = novo_par(fim, "Painel 4 — Regressões e hipóteses", negrito=True, just=False)
fim = figura(fim, "regressoes.png", "Figura 5. Variação % de (1 + dias de permanência) por +1 profissional/mil hab. (IC 95%), por categoria e controles (modelo principal).", 12)
def cel(cen, cat, esp):
    w = reg[(reg.cenario == cen) & (reg.categoria == cat) & (reg.especificacao == esp)].iloc[0]
    pv = "p < 0,001" if w.p < 0.001 else "p = " + br(w.p, 3)
    return f"{w.efeito_pct:+.1f}% ({pv})".replace(".", ",").replace("-", "−")
lin = [[c.replace("Técnicos e auxiliares de enfermagem", "Técnicos e auxiliares"), cel("Principal", c, "Sem controle"), cel("Principal", c, "Só UTI"), cel("Principal", c, "Só porte"), cel("Principal", c, "Porte e UTI"), cel("Sem Porto Alegre", c, "Porte e UTI")] for c in ["Médicos", "Enfermeiros", "Técnicos e auxiliares de enfermagem"]]
fim = tabela(fim, ["+1 profissional por mil hab.", "Sem controle", "Só UTI", "Só porte", "Porte e UTI", "Porte e UTI, sem Porto Alegre"], lin, [3.2, 2.6, 2.6, 2.6, 2.6, 2.8], tam=8)
fim = novo_par(fim, "Tabela 1. OLS em log(1 + dias), erros-padrão agrupados por município (91 clusters; 90 sem Porto Alegre).", italico=True, tam=9, just=False)
fim = novo_par(fim, "H3 é sustentada quanto ao porte. Quanto à gravidade, o ajuste pelo uso de UTI não removeu a associação, o que não descarta o papel de outras dimensões de gravidade não medidas. As associações brutas são positivas (+3% a +14%) e persistem com controle só de UTI (+3% a +13%); invertem com controle só de porte (−2% a −4%). "
               "O uso de UTI, único indicador de gravidade disponível, não explica a associação. Sem Porto Alegre, que concentra metade das internações e a maior oferta, a associação bruta desaparece nas três categorias. "
               "H1 tem sustentação fraca: técnicos e auxiliares são o único grupo com permanência menor após o ajuste (−3,4%, p = 0,018; −3,6% sem Porto Alegre, p < 0,001), mas o p do modelo principal, corrigido por Bonferroni para as três categorias, é 0,053. "
               "As ofertas são correlacionadas (r = 0,75 entre técnicos e enfermeiros) e, com as três categorias no mesmo modelo, os técnicos vão a −6,9% e os enfermeiros a +16,7% (p = 0,085): as estimativas dependem da especificação. "
               "H2 não é sustentada: médicos não têm associação ajustada. Duas ressalvas de método: a UTI pode ser consequência do cuidado e viesar o ajuste, e o porte entra como um único termo linear em log(população), o que pode deixar confusão residual. "
               "Na análise por hospital (log do número de profissionais, 106 clusters, sem controle de porte do hospital) a associação é positiva e, para enfermeiros e técnicos, significativa; é compatível com hospitais maiores receberem casos mais complexos, o que não foi testado.")
dec = [["H1 (enfermagem)", "Técnicos e auxiliares: " + cel("Principal", "Técnicos e auxiliares de enfermagem", "Porte e UTI") + ", Bonferroni 0,053; sem Porto Alegre " + cel("Sem Porto Alegre", "Técnicos e auxiliares de enfermagem", "Porte e UTI") + ". Enfermeiros: " + cel("Principal", "Enfermeiros", "Porte e UTI") + ".", "Sustentação fraca (só técnicos e auxiliares)"],
       ["H2 (médicos)", "Médicos: " + cel("Principal", "Médicos", "Porte e UTI") + ".", "Não sustentada"],
       ["H3 (porte)", "Efeito bruto positivo e significativo nas três categorias; com controle só de porte, inverte o sinal (−2% a −4%).", "Sustentada"],
       ["H3 (gravidade)", "Com controle só de UTI, o efeito continua positivo e significativo (+3% a +13%).", "Não sustentada para o uso de UTI; outras dimensões de gravidade não foram medidas"]]
fim = tabela(fim, ["Hipótese", "Resultado", "Decisão"], dec, [3.0, 9.6, 3.8])
fim = novo_par(fim, "Tabela 2. Decisão sobre as hipóteses, segundo o critério da seção 3.2.", italico=True, tam=9, just=False)
fim = novo_par(fim, "Painel 5 — Previsão mensal de internações e dias-leito", negrito=True, just=False)
fim = figura(fim, "previsao.png", "Figura 6. Internações e dias-leito por mês: registrado, previsão no teste (jan–jun/2025) e projeção (jul–dez/2025).", 15.5)
pj_i, pj_d = pj.internacoes.sum(), pj.dias_leito.sum(); reg_i, reg_d = pj.internacoes_registrado.sum(), pj.dias_leito_registrado.sum()
fim = novo_par(fim, "A previsão passou a estimar a demanda: o total mensal de internações e de dias-leito do estado. O modelo, escolhido antes do teste, combina uma tendência linear com a sazonalidade de cada mês do ano. "
               "Ele foi treinado com jan/2023 a dez/2024 e testado só em meses completos, de jan a jun/2025: a partir de julho de 2025 a permanência registrada cai (de cerca de 6,6 para 5,4 dias), o que sugere atraso no registro de internações longas. "
               "Para saber se o modelo agrega valor, ele é comparado com dois palpites simples: a média mensal de 2024 e o mesmo mês do ano anterior.")
lp = [[s_, m_.replace(" (modelo)", ""), br(pm.loc[(s_, m_), "MAPE (%)"]) + "%", br(pm.loc[(s_, m_), "MAE"], 0), sg(pm.loc[(s_, m_), "viés do total (%)"]) + "%"]
      for s_ in ["Internações", "Dias-leito"] for m_ in [MOD, "Média de 2024", "Mesmo mês de 2024"]]
fim = tabela(fim, ["Série", "Método", "Erro médio mensal (MAPE)", "Erro absoluto médio por mês", "Viés do total do semestre"], lp, [2.4, 5.0, 3.0, 3.0, 3.0])
fim = novo_par(fim, "Tabela 3. Teste de jan a jun/2025 (treino jan/2023 a dez/2024).", italico=True, tam=9, just=False)
fim = novo_par(fim, f"Nas internações, o modelo erra em média {br(mape('Internações'))}% por mês, contra {br(mape('Internações', 'Média de 2024'))}% da média de 2024 e {br(mape('Internações', 'Mesmo mês de 2024'))}% do mesmo mês do ano anterior, e acerta o total do semestre com viés de {sg(vies('Internações'))}%. "
               f"Nos dias-leito, o modelo ({br(mape('Dias-leito'))}%) não supera a média de 2024 ({br(mape('Dias-leito', 'Média de 2024'))}%): a permanência varia muito de um mês para outro, e dois anos de histórico ainda não bastam para separar sazonalidade de ruído. "
               "Por isso, para dias-leito, a recomendação é usar a média dos últimos 12 meses como referência e revisar o modelo quando houver mais anos completos.")
fim = novo_par(fim, f"Para o gestor, o modelo foi reajustado com todos os meses completos (jan/2023 a jun/2025) e projeta para jul a dez/2025 cerca de {br(pj_i, 0)} internações e {br(pj_d, 0)} dias-leito. "
               f"Como referência de ocupação, a média de dias-leito dos últimos 12 meses completos (jul/2024 a jun/2025) equivale a cerca de {br(pj.leitos_media_12m.iloc[0], 0)} leitos ocupados por dia por acidentados de transporte (aproximação: os dias-leito são atribuídos ao mês da internação; ver 3.4). Até agora, esses meses têm {br(reg_i, 0)} internações registradas ({sg(100*(reg_i/pj_i-1))}% em relação à projeção) e {br(reg_d, 0)} dias-leito ({sg(100*(reg_d/pj_d-1))}%). "
               "A diferença pequena nas internações e grande nos dias-leito é compatível com atraso no registro de internações longas, mas não confirma, sozinha, essa causa.")

fim = novo_par(fim, "3.4 Limitações", negrito=True, just=False)
fim = novo_par(fim, "A análise é associativa. A equipe é medida por município (não por hospital), em um único mês (dez/2024) aplicado a 2023–2025, e o cadastro conta vínculos, não jornada. A categoria 3222 inclui auxiliares de enfermagem e profissionais da atenção básica, que não atuam no hospital. "
               "Porto Alegre responde por metade da amostra, e por isso os resultados são mostrados com e sem ela. Óbitos (2,2%) truncam a permanência; a análise sem óbitos, em resultados/regressoes.csv, dá resultados equivalentes. "
               "Os dados a partir de julho de 2025 provavelmente estão incompletos; por isso a previsão foi testada só em jan a jun/2025, e as análises que usam 2025 inteiro (Painéis 1 a 4) podem subestimar a permanência desse ano. Os dias-leito mensais somam toda a permanência de cada internação no mês em que ela começou: uma internação que atravessa dois meses fica inteira no primeiro. Por isso, a conversão em leitos ocupados por dia é uma aproximação da ocupação, e não um censo diário; na média de 12 meses, o efeito se limita às bordas do período.")

fim = novo_par(fim, "3.5 Privacidade e LGPD", negrito=True, just=False)
fim = novo_par(fim, "O recorte publicado no GitHub vem dos arquivos RD do SIH/SUS, que o DATASUS disponibiliza como dados abertos, sem identificadores diretos: não há nome, CPF, endereço nem número do Cartão SUS. "
               "O recorte traz menos campos do que o arquivo de origem (não inclui, por exemplo, CEP nem município de residência), e o CPF dos profissionais do CNES-PF é usado apenas no processamento local, para contar profissionais distintos, sem aparecer no recorte. "
               "Mesmo assim, dados por internação com datas, idade, sexo e hospital podem permitir identificação indireta em algumas situações, por exemplo em hospitais pequenos ou em casos raros. "
               "Optou-se por manter o recorte no nível da internação para que o notebook reproduza as regressões e a previsão. Uma versão com datas reduzidas a ano e mês e idade em faixas bastaria para todas as análises e reduziria esse risco residual, e é o próximo passo recomendado antes de ampliar o uso do repositório.")

for i in (6, 8, 11, 12, 13, 14, 15):
    pass
for pp in (P[6], P[8], P[11], P[12], P[13], P[14], P[15]):
    for r in pp.runs: r.font.color.rgb = RGBColor(0, 0, 0); r.italic = False
for i in (5, 7, 10): P[i].paragraph_format.keep_with_next = True
saida = RAIZ/"docs"/"Relatorio_Fase2.docx"; doc.save(saida); print(saida)
