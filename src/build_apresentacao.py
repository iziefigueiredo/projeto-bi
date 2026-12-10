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
kg = pd.read_csv(R/"kpi_geral.csv", index_col=0).iloc[:, 0]; pm = pd.read_csv(R/"previsao_metricas.csv").set_index(["serie", "metodo"])
pj = pd.read_csv(R/"previsao_projecao.csv"); MOD = "Tendência + sazonalidade (modelo)"
mape = lambda serie, metodo=MOD: pm.loc[(serie, metodo), "MAPE (%)"]
sg = lambda x: f"{x:+.1f}".replace(".", ",").replace("-", "−")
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

REPO = "https://github.com/iziefigueiredo/projeto-bi"
COLAB = "https://colab.research.google.com/github/iziefigueiredo/projeto-bi/blob/main/notebooks/painel_bi.ipynb"
def links(slide, x, y, w):
    tb = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(900000)); tf = tb.text_frame; tf.word_wrap = True
    for i, (rot, url) in enumerate([("Repositório (código, dados, relatório): ", REPO), ("Dashboards no Colab: ", COLAB)]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = rot; r.font.size = Pt(22); r.font.bold = True; r.font.color.rgb = NAVY
        r2 = p.add_run(); r2.text = url if i == 0 else "abrir notebook"; r2.font.size = Pt(22); r2.font.underline = True; r2.font.color.rgb = RGBColor(0x1A, 0x55, 0xC0); r2.hyperlink.address = url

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
    B("A oferta municipal de médicos, enfermeiros e técnicos e auxiliares de enfermagem por mil habitantes está associada ao tempo de internação dos acidentados de trânsito?", 34),
    B("Recorte: internações com CID-10 V01–V89 em hospitais do RS, 2023–2025 (91 municípios, 106 hospitais), com cadastro de profissionais do CNES e população do IBGE.", 28, GRAY)])

# 3 — arquitetura
s = novo("Solução reprodutível no Google Colab, sobre dados públicos")
pic = imagem(s, "diagrama.png", X0, Y0, w=W0)
if pic.height > 4800000: k = 4800000/pic.height; pic.width, pic.height = int(pic.width*k), 4800000
pic.left = X0 + (W0-pic.width)//2; h = pic.height
texto(s, X0, Y0+h+150000, W0, 900000, [B("Coleta → limpeza e recorte → qualidade e KPIs → regressões e previsão → painéis.", 26, GRAY)])
links(s, X0, Y0+h+750000, W0)

# 4 — KPIs
s = novo("Seis indicadores acompanham demanda, ocupação e equipe")
cw, ch, gx, gy = 4600000, 2150000, 372000, 300000
kp = [(br(kg["Internações"], 0), "Internações"), (f"{br(kg['Permanência média (dias)'])} d", "Permanência média (mediana 4 d)"), (br(kg["Dias-leito ocupados"], 0), "Dias-leito ocupados"),
      (f"{br(kg['% com UTI'])}%", "Internações com UTI"), (f"{br(kg['Letalidade hospitalar (%)'])}%", "Letalidade hospitalar"), ("4,4 · 1,8 · 4,5", "Médicos · enfermeiros · técnicos/aux. por mil hab.")]
for i, (v, l) in enumerate(kp): cartao(s, X0 + (i % 3)*(cw+gx), Y0 + (i//3)*(ch+gy), cw, ch, v, l)
texto(s, X0, Y0 + 2*(ch+gy) + 50000, W0, 1000000, [B(f"Indicadores de Analytics: efeito ajustado da equipe sobre (1 + dias de permanência) (técnicos e auxiliares: −3,4%, p = 0,018; Bonferroni 0,053) e erro da previsão mensal de internações ({br(mape('Internações'))}% por mês).", 28, GRAY)])

# 5 — perfil
s = novo("UTI, idade e urgência marcam as maiores diferenças de permanência")
pic = imagem(s, "perfil.png", X0, Y0 - 100000, w=12600000); pic.left = X0 + (W0-pic.width)//2
texto(s, X0, pic.top + pic.height + 150000, W0, 2400000, [B("• UTI: 11,4 dias, contra 5,9 sem UTI. Idosos (75+): 8,2 dias, contra 4,6 até 14 anos.", 30),
    B("• Urgências (86% dos casos) ficam 7,3 dias; internações eletivas, 4,0.", 30),
    B("• Perfil e UTI explicam 15% da variação do log da permanência; a equipe isolada, 6%, e soma 2 pontos. 83% segue sem explicação.", 30)])

# 6 — dispersão
s = novo("Sem ajuste, mais equipe parece significar internação mais longa")
imagem(s, "dispersao.png", X0, Y0, w=7900000)
texto(s, X0+8300000, Y0, W0-8300000, 6300000, [H("O que o gráfico mostra", 34),
    B("• Porto Alegre reúne 50% das internações: 8,2 dias, contra 5,4 no resto do estado, e a maior oferta (13,3 técnicos por mil hab.).", 28),
    B("• Sem Porto Alegre, a associação bruta desaparece nas três categorias.", 28),
    B("• Correlação entre equipe e permanência é fraca (0,08 a 0,22).", 28),
    ("Associação bruta não é efeito da equipe.", 28, True, ORANGE)])

# 7 — regressões
s = novo("Ajustado por porte, só técnicos e auxiliares seguem negativos")
imagem(s, "regressoes.png", X0, Y0, w=7900000)
texto(s, X0+8300000, Y0, W0-8300000, 6300000, [H("Hipóteses", 34),
    B("• H1, mais enfermagem, internação mais curta: fraca. Técnicos e auxiliares −3,4% (p = 0,018), mas não passa na correção de Bonferroni (0,053).", 26),
    B("• H2, mais médicos, internação mais curta: não sustentada.", 26),
    B("• H3, porte e gravidade explicam a associação bruta: vale para o porte (o sinal inverte); o ajuste por UTI não a remove, mas outras dimensões de gravidade não foram medidas.", 26),
    B("Efeitos em % de (1 + dias). Critério: negativo com p < 0,05 após Bonferroni (3 categorias).", 22, GRAY),
    ("Associativo, não causal.", 26, True, ORANGE)])

# 8 — previsão
leitos = pj.leitos_media_12m.iloc[0]
s = novo(f"2º semestre de 2025: cerca de {br(pj.internacoes.sum(), 0)} internações e {br(leitos, 0)} leitos ocupados por dia")
imagem(s, "previsao.png", X0, Y0, w=8600000)
texto(s, X0+9000000, Y0, W0-9000000, 6300000, [H("Previsão mensal", 34),
    B(f"• Internações: erro de {br(mape('Internações'))}% por mês no teste (jan–jun/2025), contra {br(mape('Internações', 'Média de 2024'))}% da média de 2024.", 26),
    B(f"• Projeção jul–dez/2025: {br(pj.internacoes.sum(), 0)} internações, cerca de {br(pj.internacoes.mean(), 0)} por mês.", 26),
    B(f"• Dias-leito: o modelo ({br(mape('Dias-leito'))}%) ainda não supera a média de 2024 ({br(mape('Dias-leito', 'Média de 2024'))}%). A referência é a média dos últimos 12 meses: cerca de {br(leitos, 0)} leitos por dia (aproximação).", 26),
    ("Planejar leitos pelo volume previsto de internações.", 26, True, ORANGE)])

# 9 — recomendações
s = novo("Recomendações para o gestor e limites da análise")
texto(s, X0, Y0, 7300000, 6300000, [H("Recomendações", 34),
    B("• Monitorar leitos pelo volume de urgências, idosos e UTI, que concentram a permanência.", 28),
    B("• Não usar a oferta municipal de profissionais, isolada, para explicar permanência.", 28),
    B("• Investigar técnicos e auxiliares com dados por hospital.", 28),
    B("• Planejar leitos pela projeção mensal de internações.", 28)])
texto(s, X0+7800000, Y0, W0-7800000, 6300000, [H("Limites", 34, cor=ORANGE),
    B("• Associação, não causalidade; UTI mede gravidade e pode viesar o ajuste.", 28),
    B("• Equipe por município, só em dez/2024; inclui atenção básica e auxiliares.", 28),
    B("• Porto Alegre pesa 50% da amostra e conduz o efeito bruto.", 28),
    B("• 2025 provavelmente incompleto a partir de julho; a previsão usa só jan–jun/2025.", 28)])

links(s, X0, 8300000, W0)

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
