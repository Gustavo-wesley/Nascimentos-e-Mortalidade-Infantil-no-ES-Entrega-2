import logging
from datetime import datetime

import config

_arquivo = config.PASTA_LOGS / f"etl_{datetime.now():%Y%m%d_%H%M%S}.log"


def get_logger(nome):
    log = logging.getLogger(nome)
    if not log.handlers:
        log.setLevel(logging.INFO)
        fmt = logging.Formatter("%(asctime)s [%(name)s] %(levelname)s - %(message)s", "%H:%M:%S")
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        fh = logging.FileHandler(_arquivo, encoding="utf-8")
        fh.setFormatter(fmt)
        log.addHandler(sh)
        log.addHandler(fh)
    return log
