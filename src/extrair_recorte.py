"""Extrai o recorte da Fase 2: internações V01-V89, RS, 2023-2025, + indicadores de equipe (CNES PF, dez/2024).
Uso: CNES_PF="/caminho/PFRS2412.parquet/*.parquet" python src/extrair_recorte.py
"""
import json, os
from pathlib import Path
import duckdb

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "dados" / "sih_rs_2021_2025.duckdb"
POP = RAIZ / "dados" / "pop_rs_2024.json"
PF = os.environ.get("CNES_PF", str(RAIZ / "dados" / "brutos" / "PFRS2412.parquet" / "*.parquet"))   # parquet bruto do CNES-PF (dez/2024), fora do repositório
SAIDA = RAIZ / "dados"

c = duckdb.connect(str(DB), read_only=True)

# população IBGE 2024 (código de 7 dígitos -> 6 dígitos via tabela municipios)
pop = [(int(r["D1C"]), int(r["V"])) for r in json.loads(POP.read_text())[1:] if r["V"].isdigit()]
c.execute("create temp table pop7(cod7 bigint, pop bigint)")
c.executemany("insert into pop7 values (?,?)", pop)
c.execute("""create temp table pop as
  select m.CO_MUNICIPIO_6D::varchar cod6, p.pop from pop7 p
  join municipios m on m.CO_MUNICIPIO_7D::bigint = p.cod7""")

# equipe por município (todos os estabelecimentos) e por hospital, CPFs distintos
CAT = """case when CBO like '225%' then 'medicos' when CBO like '2235%' then 'enfermeiros'
 when CBO like '3222%' then 'tecnicos_enf' end"""
c.execute(f"""create temp table prof as select CNES, CODUFMUN, {CAT} cat, CPF_PROF
  from '{PF}' where CBO like '225%' or CBO like '2235%' or CBO like '3222%'""")
c.execute("""create temp table eq_mun as select CODUFMUN cod6, cat, count(distinct CPF_PROF) n
  from prof group by 1,2""")
c.execute("""create temp table eq_mun_w as select e.cod6, p.pop,
  max(case when cat='medicos' then n end) medicos,
  max(case when cat='enfermeiros' then n end) enfermeiros,
  max(case when cat='tecnicos_enf' then n end) tecnicos_enf
  from eq_mun e join pop p using(cod6) group by 1,2""")
c.execute("""create temp table eq_hosp as select CNES,
  count(distinct case when cat='medicos' then CPF_PROF end) h_medicos,
  count(distinct case when cat='enfermeiros' then CPF_PROF end) h_enfermeiros,
  count(distinct case when cat='tecnicos_enf' then CPF_PROF end) h_tecnicos_enf
  from prof group by 1""")

diag = "regexp_matches(coalesce({c},''),'^V[0-8][0-9]')"
cols = ["DIAG_PRINC","DIAG_SECUN"]+[f"DIAGSEC{i}" for i in range(1,10)]
filtro = " or ".join(diag.format(c=x) for x in cols)

c.execute(f"""create temp table int_ as
select i.N_AIH, i.CNES, h.NO_HOSPITAL, h.MUNIC_MOV::varchar cod6_hosp, m.NO_MUNICIPIO municipio,
  i.DT_INTER, year(i.DT_INTER) ano, month(i.DT_INTER) mes, i.DT_SAIDA, i.DIAS_PERM,
  i.IDADE, i.SEXO, i.CAR_INT, i.MARCA_UTI, (i.MARCA_UTI<>0) uti, i.MORTE,
  i.DIAG_PRINC, left(i.DIAG_PRINC,1) lesao_grupo, i.VAL_TOT
from internacoes i join hospital h using(CNES)
left join municipios m on m.CO_MUNICIPIO_6D::varchar = h.MUNIC_MOV::varchar
where year(i.DT_INTER) between 2023 and 2025 and ({filtro})""")

c.execute("""copy (select a.*, e.pop, e.medicos, e.enfermeiros, e.tecnicos_enf,
   1000.0*e.medicos/e.pop medicos_1000, 1000.0*e.enfermeiros/e.pop enfermeiros_1000,
   1000.0*e.tecnicos_enf/e.pop tecnicos_enf_1000,
   q.h_medicos, q.h_enfermeiros, q.h_tecnicos_enf
 from int_ a left join eq_mun_w e on e.cod6=a.cod6_hosp left join eq_hosp q using(CNES) order by a.N_AIH)
 to '%s' (format parquet)""" % (SAIDA / "internacoes_recorte.parquet"))

print(c.execute("select count(*), count(distinct N_AIH), count(distinct cod6_hosp), count(distinct CNES) from int_").fetchall())
print(c.execute("select count(*) from int_ a left join eq_mun_w e on e.cod6=a.cod6_hosp where e.pop is null").fetchall(), "sem população/equipe")
print(c.execute("select ano,count(*),round(avg(DIAS_PERM),2) from int_ group by 1 order by 1").fetchall())
print(c.execute("select min(DIAS_PERM),max(DIAS_PERM),sum(DIAS_PERM<0),sum(DIAS_PERM>90),sum(DIAS_PERM is null) from int_").fetchall())
