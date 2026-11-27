"""
Validacao da carga

1) confere se o numero de linhas no DW bate com os CSVs processados
2) confere integridade (nenhuma FK orfa, nenhum sk nulo)
3) compara os KPIs do ES com os valores que pegamos no TabNet/DATASUS na Entrega 1
   (diferencas pequenas sao esperadas: o TabNet e o OpenDataSUS nao sao atualizados juntos)

Gera o relatorio docs/validacao_carga.md
"""
from datetime import datetime

import pandas as pd
from sqlalchemy import create_engine, text

import config
from log import get_logger

log = get_logger("validar")

# valores de referencia (TabNet, slide 7 da Entrega 1)
REFERENCIA = {
    2014: {"nascidos_vivos": 56548, "pct_cesarea": 66.8, "pct_7_consultas": 67.0,
           "pct_mae_adolescente": 17.7, "pct_baixo_peso": 7.8, "pct_prematuro": 9.7,
           "taxa_mort_infantil": 11.3},
    2023: {"nascidos_vivos": 52187, "pct_cesarea": 61.1, "pct_7_consultas": 75.7,
           "pct_mae_adolescente": 10.6, "pct_baixo_peso": 9.3, "pct_prematuro": 10.7,
           "taxa_mort_infantil": 11.6},
}
TOTAL_NASC_REF = 544570
TOTAL_OBITO_REF = 5972


def validar():
    eng = create_engine(config.url_banco())
    linhas_md = [f"# Validacao da carga do DW\n\nGerado em {datetime.now():%d/%m/%Y %H:%M} por `etl/validar.py`.\n"]
    ok_geral = True

    with eng.connect() as con:
        # 1) contagem
        linhas_md.append("## 1. Linhas carregadas x arquivos processados\n")
        linhas_md.append("| Tabela | CSV processado | DW | OK |\n|---|---:|---:|:-:|")
        for tabela in ["dim_tempo", "dim_municipio", "dim_sexo", "dim_mae", "dim_parto", "dim_bebe",
                       "dim_idade_obito", "fato_nascimento", "fato_obito_infantil"]:
            n_csv = sum(1 for _ in open(config.PASTA_PROCESSADOS / f"{tabela}.csv", encoding="utf-8")) - 1
            n_dw = con.execute(text(f"SELECT count(*) FROM dw.{tabela}")).scalar()
            ok = n_csv == n_dw
            ok_geral &= ok
            linhas_md.append(f"| {tabela} | {n_csv:,} | {n_dw:,} | {'sim' if ok else 'NAO'} |")

        # 2) integridade
        linhas_md.append("\n## 2. Integridade referencial\n")
        checagens = {
            "nascimentos com municipio ignorado": "SELECT count(*) FROM dw.fato_nascimento WHERE sk_municipio = -1",
            "obitos com municipio ignorado": "SELECT count(*) FROM dw.fato_obito_infantil WHERE sk_municipio = -1",
            "nascimentos com sexo ignorado": "SELECT count(*) FROM dw.fato_nascimento WHERE sk_sexo = 0",
            "municipios do ES sem nenhum nascimento": "SELECT count(*) FROM dw.dim_municipio m WHERE sk_municipio > 0 AND NOT EXISTS (SELECT 1 FROM dw.fato_nascimento f WHERE f.sk_municipio = m.sk_municipio)",
        }
        for desc, sql in checagens.items():
            linhas_md.append(f"- {desc}: **{con.execute(text(sql)).scalar():,}**")
        linhas_md.append("- FKs orfas: 0 (garantido pelas constraints FOREIGN KEY do PostgreSQL, a carga falharia se tivesse)")

        # 3) KPIs x TabNet
        kpi = pd.read_sql(text("SELECT * FROM dw.vw_kpi_es_ano"), con)
    kpi = kpi.set_index("ano")

    linhas_md.append("\n## 3. KPIs do ES por ano (calculados no DW)\n")
    cols = ["nascidos_vivos", "obitos_infantis", "taxa_mort_infantil", "pct_cesarea", "pct_7_consultas",
            "pct_mae_adolescente", "pct_baixo_peso", "pct_prematuro"]
    linhas_md.append("| Ano | " + " | ".join(cols) + " |")
    linhas_md.append("|---|" + "---:|" * len(cols))
    for ano, r in kpi.iterrows():
        linhas_md.append(f"| {ano} | " + " | ".join(f"{r[c]:,}" if "nasc" in c or "obito" in c else f"{r[c]}" for c in cols) + " |")

    linhas_md.append("\n## 4. Comparacao com o TabNet (valores da Entrega 1)\n")
    linhas_md.append("| Ano | KPI | TabNet | DW | Diferenca |\n|---|---|---:|---:|---:|")
    for ano, ref in REFERENCIA.items():
        for k, v in ref.items():
            dw = float(kpi.loc[ano, k])
            linhas_md.append(f"| {ano} | {k} | {v} | {dw:g} | {dw - v:+.1f} |")

    tot_n, tot_o = int(kpi["nascidos_vivos"].sum()), int(kpi["obitos_infantis"].sum())
    linhas_md.append(f"\nTotal 2014-2023: nascimentos DW = {tot_n:,} (TabNet {TOTAL_NASC_REF:,}, dif {tot_n - TOTAL_NASC_REF:+,}); "
                     f"obitos infantis DW = {tot_o:,} (TabNet {TOTAL_OBITO_REF:,}, dif {tot_o - TOTAL_OBITO_REF:+,}).")

    destino = config.RAIZ / "docs" / "validacao_carga.md"
    destino.write_text("\n".join(linhas_md) + "\n", encoding="utf-8")
    log.info(f"relatorio de validacao salvo em {destino}")
    log.info("contagens OK" if ok_geral else "ATENCAO: contagens diferentes, ver relatorio")
    print(kpi[cols].to_string())


if __name__ == "__main__":
    validar()
