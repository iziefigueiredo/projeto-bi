import nbformat as nbf
from pathlib import Path
nb = nbf.v4.new_notebook(); c = nb.cells
md = lambda s: c.append(nbf.v4.new_markdown_cell(s)); code = lambda s: c.append(nbf.v4.new_code_cell(s))
md("""# Internações por acidente de transporte no RS × equipe de saúde
**Projeto em Business Intelligence e Analytics — Fase 2** · Plataforma: Google Colab (Python + Plotly)

Pergunta: a oferta municipal de médicos, enfermeiros e técnicos e auxiliares de enfermagem por mil habitantes está associada à permanência das internações por acidente de transporte (CID V01–V89) no RS, 2023–2025?

Para executar no Colab: *Ambiente de execução → Executar tudo*. O notebook clona o repositório, lê o recorte em `dados/internacoes_recorte.parquet` e reproduz KPIs, regressões, previsão e painéis.""")
code('''import sys, os, subprocess
REPO_URL = "https://github.com/iziefigueiredo/projeto-bi.git"  # ajustar após criar o repositório
if "google.colab" in sys.modules:
    if not os.path.exists("projeto-bi"):
        subprocess.run(["git", "clone", REPO_URL], check=True)
    os.chdir("projeto-bi")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "statsmodels", "plotly", "pyarrow"], check=True)
os.chdir("src" if os.path.isdir("src") else "../src")   # os scripts importam o módulo comum.py
print("diretório de trabalho:", os.path.basename(os.getcwd()))''')
md("## 1. Qualidade dos dados e KPIs")
code('''%run qualidade_kpis.py''')
md("""**Leitura.** Sem duplicados, nulos nos campos-chave nem permanências negativas; 5 internações passam de 90 dias e foram mantidas. A permanência média é 6,8 dias, mas a mediana é 4: poucas internações muito longas puxam a média, e por isso a análise usa log(1 + dias).""")
md("## 2. Regressões (H1–H3)")
code('''%run analise.py''')
md("""**Leitura.** Na associação bruta, mais profissionais por mil habitantes aparecem com permanência *maior* (+3% a +14%). Controlar só a UTI não muda isso; controlar o porte do município inverte o sinal. Sem Porto Alegre, que tem metade das internações e a maior oferta, a associação bruta desaparece. Após o ajuste, só técnicos e auxiliares de enfermagem seguem negativos (≈ −3,4%, p = 0,018; Bonferroni 0,053), e a estimativa varia com a especificação (−6,9% com as três categorias no mesmo modelo). H3 vale para o porte, não para a gravidade; H1 tem sustentação fraca; H2 não se sustenta.""")
md("## 3. Dashboards")
code('''%run paineis.py
for titulo, fig in figs:
    print(titulo); fig.show()''')
md("""## 4. Previsão de dias-leito
O modelo (gradient boosting, treino 2023–24, teste 2025, sem UTI nem óbito como variáveis) erra o total de dias-leito em +9,4%; a média do treino, em +12,5%; a mediana, em −36,3%. A vantagem sobre a média é pequena, e por internação o modelo não supera a mediana. O teste usa as internações observadas de 2025: prevê a permanência, não a demanda.""")
code('''import pandas as pd
pd.read_csv("../resultados/previsao_metricas.csv", index_col=0).round(2)''')
nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
nbf.write(nb, Path(__file__).resolve().parents[1]/"notebooks"/"painel_bi.ipynb")
