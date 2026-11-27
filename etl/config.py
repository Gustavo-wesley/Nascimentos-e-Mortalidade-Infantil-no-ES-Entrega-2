"""
Configuracoes gerais do ETL (caminhos, anos, urls e conexao com o banco).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# pastas
PASTA_BRUTOS = RAIZ / "dados" / "brutos"          # zips baixados (nao vao pro git)
PASTA_STAGING = RAIZ / "dados" / "staging"        # recorte do ES, ainda sem tratamento
PASTA_PROCESSADOS = RAIZ / "dados" / "processados"  # tabelas prontas (csv) que vao pro DW
PASTA_LOGS = RAIZ / "etl" / "logs"

for p in (PASTA_BRUTOS, PASTA_STAGING, PASTA_PROCESSADOS, PASTA_LOGS):
    p.mkdir(parents=True, exist_ok=True)

# periodo do trabalho
ANO_INICIO = 2014
ANO_FIM = 2023
ANOS = list(range(ANO_INICIO, ANO_FIM + 1))

# codigo da UF do Espirito Santo no IBGE
UF_ES = "32"

# fontes
BASE_S3 = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br"


def url_sinasc(ano):
    # 2014 e 2015 tem nome diferente no portal (DNBR), o resto e SINASC_ano
    if ano <= 2015:
        return f"{BASE_S3}/SINASC/csv/DNBR{ano}_csv.zip"
    return f"{BASE_S3}/SINASC/csv/SINASC_{ano}_csv.zip"


def url_sim(ano):
    return f"{BASE_S3}/SIM/csv/Mortalidade_Geral_{ano}_csv.zip"


URL_IBGE_MUNICIPIOS = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/32/municipios"

# banco (PostgreSQL)
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "postgres")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "dw_nascimentos_es")
DB_SCHEMA = "dw"


def url_banco(nome=None):
    return f"postgresql+psycopg2://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{nome or DB_NAME}"
