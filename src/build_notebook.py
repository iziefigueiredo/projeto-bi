import nbformat as nbf
from pathlib import Path
nb = nbf.v4.new_notebook(); c = nb.cells
md = lambda s: c.append(nbf.v4.new_markdown_cell(s)); code = lambda s: c.append(nbf.v4.new_code_cell(s))
md("""# Internações por acidente de transporte no RS × equipe de saúde
**Projeto em Business Intelligence e Analytics — Fase 2** · Plataforma: Google Colab (Python + Plotly)

Pergunta: a oferta municipal de médicos, enfermeiros e técnicos e auxiliares de enfermagem por mil habitantes está associada à permanência das internações por acidente de transporte (CID V01–V89) no RS, 2023–2025?

Para executar no Colab: *Ambiente de execução → Executar tudo*. O notebook clona o repositório, lê o recorte em `dados/internacoes_recorte.parquet` e reproduz KPIs, regressões, previsão mensal e painéis.""")
code('''import sys, os, subprocess
REPO_URL = "https://github.com/iziefigueiredo/projeto-bi.git"  # ajustar após criar o repositório
if "google.colab" in sys.modules:
    if not os.path.exists("projeto-bi"):
        subprocess.run(["git", "clone", REPO_URL], check=True)
    os.chdir("projeto-bi")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "statsmodels", "plotly", "pyarrow", "matplotlib"], check=True)
os.chdir("src" if os.path.isdir("src") else "../src")   # os scripts importam o módulo comum.py
print("diretório de trabalho:", os.path.basename(os.getcwd()))''')
md("## 1. Qualidade dos dados e KPIs")
code('''%run qualidade_kpis.py''')
md("""**Leitura.** Sem duplicados, nulos nos campos-chave nem permanências negativas; 5 internações passam de 90 dias e foram mantidas. A permanência média é 6,8 dias, mas a mediana é 4: poucas internações muito longas puxam a média, e por isso a análise usa log(1 + dias).""")
md("""## 2. Regressões (H1–H3)
**Hipóteses.** H1: municípios com mais profissionais de enfermagem por mil habitantes têm internações mais curtas. H2: o mesmo para médicos. H3: a associação bruta é explicada pelo porte do município e pela gravidade dos casos.

**Critério.** H1 e H2 são sustentadas se o efeito ajustado por porte e UTI é negativo com p < 0,05 após Bonferroni (3 categorias) e mantém o sinal sem Porto Alegre; sustentação fraca se só passa antes da correção. H3 é sustentada para um fator se o efeito bruto significativo perde a significância ou inverte o sinal ao incluir esse fator.""")
code('''%run analise.py''')
md("""**Leitura.** Na associação bruta, mais profissionais por mil habitantes aparecem com permanência *maior* (+3% a +14%). Controlar só a UTI não muda isso; controlar o porte do município inverte o sinal. Sem Porto Alegre, que tem metade das internações e a maior oferta, a associação bruta desaparece. Após o ajuste, só técnicos e auxiliares de enfermagem seguem negativos (≈ −3,4%, p = 0,018; Bonferroni 0,053), e a estimativa varia com a especificação (−6,9% com as três categorias no mesmo modelo). Os efeitos são variações % de (1 + dias de permanência). H3 vale para o porte; o ajuste por UTI não remove a associação, mas outras dimensões de gravidade não foram medidas. H1 tem sustentação fraca; H2 não se sustenta.""")
md("## 3. Dashboards")
code('''%run paineis.py
for titulo, fig in figs:
    print(titulo); fig.show()''')
md("""## 4. Previsão mensal de internações e dias-leito
Prevê a demanda: o total mensal do estado. Treino jan/2023–dez/2024; teste só em meses completos (jan–jun/2025), porque a partir de jul/2025 a permanência registrada cai, o que sugere AIHs ainda não processadas. Os dias-leito de cada mês somam a permanência das internações iniciadas nele (aproximação da ocupação). O modelo (tendência linear + sazonalidade mensal) é comparado com a média de 2024 e com o mesmo mês do ano anterior.""")
code('''%run previsao.py''')
md("""**Leitura.** Em internações, o modelo erra 6,2% por mês, contra 7,2% da média de 2024 e 12,1% do mesmo mês do ano anterior. Em dias-leito, não supera a média de 2024 (8,9% contra 8,0%), que fica como referência: cerca de 93 leitos ocupados por dia (aproximação). A projeção de jul–dez/2025 é de cerca de 2.511 internações; os dias-leito registrados nesses meses ainda estão 22% abaixo da projeção, o que é compatível com atraso no registro das internações longas, sem confirmar sozinho essa causa.""")
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, Path(__file__).resolve().parents[1]/"notebooks"/"painel_bi.ipynb")
