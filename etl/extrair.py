"""
ETAPA E - Extracao

1) baixa os zips nacionais do SINASC e do SIM (OpenDataSUS) e o JSON de municipios do IBGE
2) le os CSVs nacionais em pedacos (chunks) e guarda so o que interessa:
   - SINASC: nascimentos de maes residentes no ES (CODMUNRES comeca com 32)
   - SIM: obitos de residentes no ES com menos de 1 ano (IDADE < 400)
   O resultado vai para dados/staging, ainda "cru" (sem tratar os codigos).

Se o arquivo ja existir ele nao e baixado de novo (da pra rodar varias vezes).
"""
import io
import json
import sys
import zipfile

import pandas as pd
import requests

import config
from log import get_logger

log = get_logger("extrair")


def baixar(url, destino):
    if destino.exists() and destino.stat().st_size > 0:
        log.info(f"ja existe, pulando download: {destino.name}")
        return destino
    log.info(f"baixando {url}")
    tmp = destino.with_suffix(destino.suffix + ".part")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        total = int(r.headers.get("Content-Length", 0))
        baixado = 0
        with open(tmp, "wb") as f:
            for bloco in r.iter_content(chunk_size=1024 * 1024):
                f.write(bloco)
                baixado += len(bloco)
        if total and baixado != total:
            raise RuntimeError(f"download incompleto de {url}")
    tmp.rename(destino)
    log.info(f"ok {destino.name} ({baixado / 1e6:.1f} MB)")
    return destino


def abrir_csv_do_zip(caminho_zip):
    """Devolve (zipfile, nome do csv dentro do zip)."""
    z = zipfile.ZipFile(caminho_zip)
    nomes = [n for n in z.namelist() if n.lower().endswith(".csv")]
    if not nomes:
        raise RuntimeError(f"nenhum csv dentro de {caminho_zip}")
    return z, nomes[0]


def ler_cabecalho(z, nome):
    with z.open(nome) as f:
        primeira = f.readline().decode("latin-1").strip()
    return primeira


def filtrar_csv(caminho_zip, destino, filtro, colunas_padrao=None):
    """Le o csv do zip em chunks e salva so as linhas que passam no filtro.

    colunas_padrao: usado quando o arquivo vem sem cabecalho (SIM 2022 e 2023,
    problema que ja tinhamos visto na entrega 1).
    """
    z, nome = abrir_csv_do_zip(caminho_zip)
    cab = ler_cabecalho(z, nome)
    tem_cabecalho = any(c.isalpha() for c in cab.split(";")[0].strip('"'))

    kwargs = dict(sep=";", dtype=str, encoding="latin-1", chunksize=200_000,
                  quotechar='"', on_bad_lines="warn", low_memory=False)
    if not tem_cabecalho:
        if colunas_padrao is None:
            raise RuntimeError(f"{nome} sem cabecalho e sem colunas padrao")
        log.warning(f"{nome} veio SEM cabecalho, usando colunas do ano anterior ({len(colunas_padrao)} colunas)")
        kwargs["header"] = None
        kwargs["names"] = colunas_padrao

    partes = []
    lidas = 0
    with z.open(nome) as f:
        for chunk in pd.read_csv(io.TextIOWrapper(f, encoding="latin-1"), **{k: v for k, v in kwargs.items() if k != "encoding"}):
            chunk.columns = [c.strip().upper() for c in chunk.columns]
            lidas += len(chunk)
            partes.append(chunk[filtro(chunk)])
    df = pd.concat(partes, ignore_index=True)
    df.to_csv(destino, sep=";", index=False, encoding="utf-8")
    log.info(f"{nome}: {lidas:,} linhas lidas -> {len(df):,} guardadas em {destino.name}")
    return list(df.columns)


def filtro_sinasc(df):
    return df["CODMUNRES"].fillna("").str.strip().str.startswith(config.UF_ES)


def filtro_sim(df):
    # IDADE no SIM: 1o digito = unidade (0 min, 1 hora, 2 dia, 3 mes, 4 ano, 5 >100 anos)
    # menor de 1 ano = unidade 0,1,2,3 ou "400" (0 anos)
    idade = df["IDADE"].fillna("").str.strip().str.zfill(3)
    menor_1_ano = idade.str[0].isin(["0", "1", "2", "3"]) | (idade == "400")
    es = df["CODMUNRES"].fillna("").str.strip().str.startswith(config.UF_ES)
    return es & menor_1_ano


def extrair_ibge():
    destino = config.PASTA_BRUTOS / "ibge_municipios_es.json"
    if destino.exists():
        log.info("ja existe, pulando download: ibge_municipios_es.json")
        return
    r = requests.get(config.URL_IBGE_MUNICIPIOS, timeout=60)
    r.raise_for_status()
    dados = r.json()
    destino.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    log.info(f"IBGE: {len(dados)} municipios do ES salvos")


def extrair(anos=None, so_download=False):
    anos = anos or config.ANOS
    extrair_ibge()

    for ano in anos:
        baixar(config.url_sinasc(ano), config.PASTA_BRUTOS / f"sinasc_{ano}.zip")
        baixar(config.url_sim(ano), config.PASTA_BRUTOS / f"sim_{ano}.zip")

    if so_download:
        return

    colunas_sim_anterior = None
    for ano in anos:
        dest = config.PASTA_STAGING / f"sinasc_es_{ano}.csv"
        if dest.exists():
            log.info(f"staging ja existe: {dest.name}")
        else:
            filtrar_csv(config.PASTA_BRUTOS / f"sinasc_{ano}.zip", dest, filtro_sinasc)

        dest = config.PASTA_STAGING / f"sim_es_{ano}.csv"
        if dest.exists():
            log.info(f"staging ja existe: {dest.name}")
            colunas_sim_anterior = list(pd.read_csv(dest, sep=";", nrows=0).columns)
        else:
            colunas_sim_anterior = filtrar_csv(config.PASTA_BRUTOS / f"sim_{ano}.zip", dest,
                                               filtro_sim, colunas_sim_anterior)


if __name__ == "__main__":
    extrair(so_download="--so-download" in sys.argv)
