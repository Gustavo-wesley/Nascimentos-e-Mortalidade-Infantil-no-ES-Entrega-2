"""
Gera docs/exemplos_antes_depois.md com algumas linhas do dado bruto (staging)
e como elas ficaram depois da transformacao (ja com as descricoes das dimensoes).
Serve so pra documentacao/apresentacao da Entrega 2.
"""
import pandas as pd
from sqlalchemy import create_engine, text

import config

COLS_SINASC = ["DTNASC", "CODMUNRES", "SEXO", "IDADEMAE", "ESCMAE", "RACACORMAE", "PARTO",
               "CONSULTAS", "GESTACAO", "PESO"]
COLS_SIM = ["DTOBITO", "CODMUNRES", "SEXO", "IDADE", "CAUSABAS"]


def md(df):
    return df.to_markdown(index=False)


def gerar():
    eng = create_engine(config.url_banco())
    out = ["# Exemplos de dados antes e depois do ETL\n",
           "Gerado por `etl/exemplos.py`. Mostra as mesmas linhas no dado bruto (recorte do ES em `dados/staging`) "
           "e depois de carregadas no DW (fato + dimensoes).\n"]

    # SINASC: pega 2014 (SEXO = M/F) e 2023 (SEXO = 1/2) pra mostrar a padronizacao
    for ano, linhas in [(2014, [0, 1, 2]), (2023, [0, 1, 2])]:
        bruto = pd.read_csv(config.PASTA_STAGING / f"sinasc_es_{ano}.csv", sep=";", dtype=str)
        out.append(f"\n## SINASC {ano} - antes (bruto, {bruto.shape[1]} colunas, mostrando 10 de interesse)\n")
        out.append(md(bruto.iloc[linhas][COLS_SINASC].fillna("(vazio)")))

    # a ordem do fato e a mesma do staging (2014 vem primeiro), entao id 1,2,3 = 3 primeiras linhas de 2014
    n_2014_a_2022 = sum(len(pd.read_csv(config.PASTA_STAGING / f"sinasc_es_{a}.csv", sep=";", usecols=[0]))
                        for a in range(2014, 2023))
    ids = [1, 2, 3, n_2014_a_2022 + 1, n_2014_a_2022 + 2, n_2014_a_2022 + 3]
    sql = f"""
        SELECT f.id_nascimento, t.ano, t.nome_mes, m.cod_municipio, m.nome AS municipio, m.regiao_imediata,
               s.sexo, ma.faixa_idade, ma.escolaridade, ma.raca_cor, p.tipo_parto, p.faixa_consultas,
               b.faixa_peso, b.faixa_semanas, f.cesarea, f.sete_mais_consultas, f.mae_adolescente,
               f.baixo_peso, f.prematuro
        FROM dw.fato_nascimento f
        JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
        JOIN dw.dim_municipio m ON m.sk_municipio = f.sk_municipio
        JOIN dw.dim_sexo s ON s.sk_sexo = f.sk_sexo
        JOIN dw.dim_mae ma ON ma.sk_mae = f.sk_mae
        JOIN dw.dim_parto p ON p.sk_parto = f.sk_parto
        JOIN dw.dim_bebe b ON b.sk_bebe = f.sk_bebe
        WHERE f.id_nascimento IN ({','.join(map(str, ids))})
        ORDER BY f.id_nascimento"""
    with eng.connect() as con:
        depois = pd.read_sql(text(sql), con)
    out.append("\n## SINASC - depois (fato_nascimento + dimensoes)\n")
    out.append("As 3 primeiras linhas sao as de 2014 acima e as 3 ultimas as de 2023.\n")
    out.append(md(depois))

    # SIM
    bruto = pd.read_csv(config.PASTA_STAGING / "sim_es_2023.csv", sep=";", dtype=str)
    out.append(f"\n## SIM 2023 - antes (bruto, {bruto.shape[1]} colunas, mostrando 5 de interesse)\n")
    out.append(md(bruto.head(3)[COLS_SIM].fillna("(vazio)")))
    n_ant = sum(len(pd.read_csv(config.PASTA_STAGING / f"sim_es_{a}.csv", sep=";", usecols=[0]))
                for a in range(2014, 2023))
    sql = f"""
        SELECT f.id_obito, t.ano, t.nome_mes, m.nome AS municipio, s.sexo, i.faixa_dias, i.componente
        FROM dw.fato_obito_infantil f
        JOIN dw.dim_tempo t ON t.sk_tempo = f.sk_tempo
        JOIN dw.dim_municipio m ON m.sk_municipio = f.sk_municipio
        JOIN dw.dim_sexo s ON s.sk_sexo = f.sk_sexo
        JOIN dw.dim_idade_obito i ON i.sk_idade_obito = f.sk_idade_obito
        WHERE f.id_obito BETWEEN {n_ant + 1} AND {n_ant + 3}
        ORDER BY f.id_obito"""
    with eng.connect() as con:
        depois = pd.read_sql(text(sql), con)
    out.append("\n## SIM 2023 - depois (fato_obito_infantil + dimensoes)\n")
    out.append("IDADE `2xx` = dias, `3xx` = meses, `0xx`/`1xx` = minutos/horas (0 dias).\n")
    out.append(md(depois))

    destino = config.RAIZ / "docs" / "exemplos_antes_depois.md"
    destino.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"salvo em {destino}")


if __name__ == "__main__":
    gerar()
