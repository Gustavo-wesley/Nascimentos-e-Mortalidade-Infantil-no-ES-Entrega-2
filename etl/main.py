"""
Executa o ETL completo: extrair -> transformar -> carregar -> validar

    python etl/main.py            # tudo
    python etl/main.py --sem-download   # pula a extracao (usa o que ja esta em dados/staging)
"""
import sys
import time

from log import get_logger
from extrair import extrair
from transformar import transformar
from carregar import carregar
from validar import validar

log = get_logger("main")

if __name__ == "__main__":
    inicio = time.time()
    if "--sem-download" not in sys.argv:
        log.info("===== EXTRACAO =====")
        extrair()
    log.info("===== TRANSFORMACAO =====")
    transformar()
    log.info("===== CARGA =====")
    carregar()
    log.info("===== VALIDACAO =====")
    validar()
    log.info(f"ETL terminou em {(time.time() - inicio) / 60:.1f} min")
