"""
ETAPA L - Carga no Data Warehouse (PostgreSQL)

1) cria o banco dw_nascimentos_es se nao existir
2) roda dw/sql/01_ddl.sql (apaga e recria o schema dw -> carga completa, reexecutavel)
3) carrega os CSVs de dados/processados com COPY (bem mais rapido que insert linha a linha)
4) cria as views de apoio (dw/sql/02_views.sql)
5) registra quantas linhas entraram em cada tabela na dw.controle_carga
"""
import psycopg2

import config
from log import get_logger

log = get_logger("carregar")

# ordem importa por causa das FKs
TABELAS = ["dim_tempo", "dim_municipio", "dim_sexo", "dim_mae", "dim_parto", "dim_bebe",
           "dim_idade_obito", "fato_nascimento", "fato_obito_infantil"]


def conectar(banco):
    return psycopg2.connect(host=config.DB_HOST, port=config.DB_PORT, user=config.DB_USER,
                            password=config.DB_PASS, dbname=banco)


def criar_banco():
    con = conectar("postgres")
    con.autocommit = True
    cur = con.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (config.DB_NAME,))
    if not cur.fetchone():
        cur.execute(f'CREATE DATABASE "{config.DB_NAME}" ENCODING \'UTF8\'')
        log.info(f"banco {config.DB_NAME} criado")
    con.close()


def rodar_sql(cur, arquivo):
    sql = (config.RAIZ / "dw" / "sql" / arquivo).read_text(encoding="utf-8")
    cur.execute(sql)
    log.info(f"executado {arquivo}")


def carregar():
    criar_banco()
    con = conectar(config.DB_NAME)
    cur = con.cursor()
    rodar_sql(cur, "01_ddl.sql")

    for tabela in TABELAS:
        caminho = config.PASTA_PROCESSADOS / f"{tabela}.csv"
        with open(caminho, encoding="utf-8") as f:
            colunas = f.readline().strip().split(";")
            f.seek(0)
            cur.copy_expert(
                f"COPY dw.{tabela} ({','.join(colunas)}) FROM STDIN WITH (FORMAT csv, DELIMITER ';', HEADER true, NULL '')",
                f,
            )
        cur.execute(f"SELECT count(*) FROM dw.{tabela}")
        n = cur.fetchone()[0]
        cur.execute("INSERT INTO dw.controle_carga (tabela, linhas) VALUES (%s, %s)", (tabela, n))
        log.info(f"dw.{tabela}: {n:,} linhas carregadas")

    rodar_sql(cur, "02_views.sql")
    con.commit()
    con.close()
    log.info("carga finalizada")


if __name__ == "__main__":
    carregar()
