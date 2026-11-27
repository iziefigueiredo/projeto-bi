"""Preenche o template PPT da Fase 2. Uso: python build_apresentacao.py"""
import copy
import pandas as pd
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from comum import RAIZ

IMG = RAIZ/"docs"/"img"; R = RAIZ/"resultados"
kg = pd.read_csv(R/"kpi_geral.csv", index_col=0).iloc[:, 0]; pm = pd.read_csv(R/"previsao_metricas.csv", index_col=0).iloc[:, 0]
br = lambda x, n=1: f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")
NAVY, ORANGE, GRAY, INK = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0xE0, 0x7B, 0x39), RGBColor(0x6B, 0x77, 0x85), RGBColor(0x22, 0x2B, 0x36)
pr = Presentation(RAIZ/"fase2"/"Template - Fase 2 - Apresentação Executiva - Projeto em Business Intelligence e Analytics.pptx")
cover, orient, base, closing = list(pr.slides)
X0, W0, Y0 = 928689, 14544674, 2500000     # área útil do layout de conteúdo

cover.placeholders[12].text_frame.text = "Isadora Ferraz e Figueiredo"

def texto(slide, x, y, w, h, itens, anchor=MSO_ANCHOR.TOP):
    """itens: lista de (texto, tamanho, negrito, cor); texto iniciando com '• ' vira marcador."""
    tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h)); tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for i, (t, sz, b, cor) in enumerate(itens):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(sz*0.45)
        r = p.add_run(); r.text = t; r.font.size = Pt(sz); r.font.bold = b; r.font.color.rgb = cor
    return tb

def titulo(slide, t):
    ph = slide.placeholders[10]; ph.left, ph.top, ph.width, ph.height = Emu(X0), Emu(1250000), Emu(W0), Emu(1100000)
    tf = ph.text_frame; tf.word_wrap = True; tf.text = t
    for p in tf.paragraphs:
        for r in p.runs: r.font.size = Pt(36); r.font.bold = True; r.font.color.rgb = NAVY
    return ph

def novo(t):
    s = pr.slides.add_slide(pr.slide_layouts[2]); titulo(s, t); return s

def cartao(slide, x, y, w, h, valor, rotulo, cor=NAVY):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(x), Emu(y), Emu(w), Emu(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor(0xEA, 0xF1, 0xF8); sh.line.color.rgb = cor; sh.line.width = Pt(1.5); sh.adjustments[0] = 0.08
    tf = sh.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; r = p.add_run(); r.text = valor; r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = cor
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; r2 = p2.add_run(); r2.text = rotulo; r2.font.size = Pt(22); r2.font.color.rgb = INK

def imagem(slide, arq, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(IMG/arq), Emu(x), Emu(y), Emu(w) if w else None, Emu(h) if h else None)

B = lambda t, sz=28, cor=INK: (t, sz, False, cor)
H = lambda t, sz=30, cor=NAVY: (t, sz, True, cor)

# 2 — problema
s = base; titulo(s, "Acidentes de transporte somam 93,7 mil dias-leito em 3 anos")
cw, gap = 3300000, 300000
for i, (v, l) in enumerate([(br(kg["Internações"], 0), "internações (2023–2025)"), (f"{br(kg['Permanência média (dias)'])} dias", "permanência média (mediana: 4)"),
                            (br(kg["Dias-leito ocupados"], 0), "dias-leito ocupados"), (f"{br(kg['% com UTI'])}%", "das internações usam UTI")]):
    cartao(s, X0 + i*(cw+gap), Y0, cw, 1900000, v, l)
texto(s, X0, 4750000, W0, 4000000, [H("Pergunta de negócio", 38),
    B("A oferta municipal de médicos, enfermeiros e técnicos de enfermagem por mil habitantes está associada ao tempo de internação dos acidentados de trânsito?", 34),
    B("Recorte: internações com CID-10 V01–V89 em hospitais do RS, 2023–2025 (91 municípios, 106 hospitais), com cadastro de profissionais do CNES e população do IBGE.", 28, GRAY)])

# 3 — arquitetura
s = novo("Solução reprodutível no Google Colab, sobre dados públicos")
pic = imagem(s, "diagrama.png", X0, Y0, w=W0)
if pic.height > 5500000: k = 5500000/pic.height; pic.width, pic.height = int(pic.width*k), 5500000
pic.left = X0 + (W0-pic.width)//2; h = pic.height
texto(s, X0, Y0+h+150000, W0, 900000, [B("Pipeline: coleta → limpeza e recorte → qualidade e KPIs → regressões e previsão → painéis. Código, dados e notebook no GitHub.", 28, GRAY)])

# 4 — KPIs
s = novo("Seis indicadores acompanham demanda, ocupação e equipe")
cw, ch, gx, gy = 4600000, 2150000, 372000, 300000
kp = [(br(kg["Internações"], 0), "Internações"), (f"{br(kg['Permanência média (dias)'])} d", "Permanência média (mediana 4 d)"), (br(kg["Dias-leito ocupados"], 0), "Dias-leito ocupados"),
      (f"{br(kg['% com UTI'])}%", "Internações com UTI"), (f"{br(kg['Letalidade hospitalar (%)'])}%", "Letalidade hospitalar"), ("4,4 · 1,8 · 4,5", "Médicos · enfermeiros · técnicos por mil hab.")]
for i, (v, l) in enumerate(kp): cartao(s, X0 + (i % 3)*(cw+gx), Y0 + (i//3)*(ch+gy), cw, ch, v, l)
texto(s, X0, Y0 + 2*(ch+gy) + 50000, W0, 1000000, [B(f"Indicadores de Analytics: efeito ajustado da equipe sobre a permanência (técnicos de enfermagem: −3,4%) e viés da previsão de dias-leito ({br(pm['viés modelo (%)'])}%).", 28, GRAY)])

# 5 — perfil
s = novo("Idade, urgência e UTI pesam mais na permanência do que a equipe")
pic = imagem(s, "perfil.png", X0, Y0 - 100000, w=12600000); pic.left = X0 + (W0-pic.width)//2
texto(s, X0, pic.top + pic.height + 150000, W0, 2400000, [B("• UTI: 11,4 dias, contra 5,9 sem UTI. Idosos (75+): 8,2 dias, contra 4,6 até 14 anos.", 30),
    B("• Urgências (86% dos casos) ficam 7,3 dias; internações eletivas, 4,0.", 30),
    B("• Comparar municípios sem ajustar o perfil dos casos confunde gravidade com equipe.", 30)])

# 6 — dispersão
s = novo("Sem ajuste, mais equipe parece significar internação mais longa")
imagem(s, "dispersao.png", X0, Y0, w=7900000)
texto(s, X0+8300000, Y0, W0-8300000, 6300000, [H("O que o gráfico mostra", 34),
    B("• Porto Alegre reúne 50% das internações: 8,2 dias, contra 5,4 no resto do estado, e a maior oferta (13,3 técnicos por mil hab.).", 28),
    B("• Santa Rosa (3,1 dias) e Torres (3,6) têm permanência curta com oferta intermediária.", 28),
    B("• Correlação entre equipe e permanência é fraca (0,08 a 0,22).", 28),
    ("Associação bruta não é efeito da equipe.", 28, True, ORANGE)])

# 7 — regressões
s = novo("Com ajuste por porte e UTI, só os técnicos mantêm efeito")
imagem(s, "regressoes.png", X0, Y0, w=7900000)
texto(s, X0+8300000, Y0, W0-8300000, 6300000, [H("Hipóteses", 34),
    B("• H3 confirmada: o efeito bruto (+3% a +14%) some ao controlar porte e UTI.", 28),
    B("• H1 parcial: técnicos −3,4% por profissional adicional/mil hab. (p = 0,018), estável sem Porto Alegre; enfermeiros sem efeito.", 28),
    B("• H2 não sustentada: médicos sem associação.", 28),
    ("Resultado associativo, não causal.", 28, True, ORANGE)])

# 8 — previsão
s = novo("A previsão acerta o total de leitos, mas não cada paciente")
imagem(s, "previsao.png", X0, Y0, w=7000000)
texto(s, X0+7400000, Y0, W0-7400000, 6300000, [H("Teste em 2025 (treino 2023–24)", 34),
    B(f"• Total previsto: {br(pm['dias-leito previstos (modelo)'],0)} dias-leito, contra {br(pm['dias-leito reais 2025'],0)} observados (viés {br(pm['viés modelo (%)'])}%). A mediana erra {br(pm['viés mediana (%)'])}%.", 28),
    B(f"• Por internação, o erro médio é {br(pm['MAE modelo (dias)'],2)} dias, pior que o da mediana ({br(pm['MAE mediana (dias)'],2)}); R² de 0,04.", 28),
    ("Útil para dimensionar capacidade; não serve para prognóstico individual.", 28, True, ORANGE)])

# 9 — recomendações
s = novo("Recomendações para o gestor e limites da análise")
texto(s, X0, Y0, 7300000, 6300000, [H("Recomendações", 38),
    B("• Monitorar leitos pelo volume de urgências, idosos e UTI, que concentram a permanência.", 32),
    B("• Não usar a oferta municipal de profissionais, isolada, para explicar permanência.", 32),
    B("• Investigar o efeito dos técnicos de enfermagem com dados por hospital.", 32),
    B("• Usar a previsão agregada para planejar capacidade (viés de +9%).", 32)])
texto(s, X0+7800000, Y0, W0-7800000, 6300000, [H("Limites", 38, cor=ORANGE),
    B("• Associação, não causalidade; UTI mede gravidade e pode viesar o ajuste.", 32),
    B("• Equipe medida por município, só em dez/2024, aplicada a 2023–2025.", 32),
    B("• Porto Alegre pesa 50% da amostra.", 32),
    B("• Dados de 2025 incompletos no fim do ano.", 32)])

# ordem: capa, conteúdo..., encerramento; remove orientações
ids = pr.slides._sldIdLst; todos = list(ids)
conteudo = todos[4:]            # slides novos
for el in conteudo: ids.remove(el)
for el in list(ids): pass
ordem = [todos[0], todos[2]] + conteudo + [todos[3]]
for el in list(ids): ids.remove(el)
for el in ordem: ids.append(el)
pr.part.drop_rel(todos[1].rId)
saida = RAIZ/"docs"/"Apresentacao_Executiva_Fase2.pptx"; pr.save(saida); print(saida, len(pr.slides), "slides")
