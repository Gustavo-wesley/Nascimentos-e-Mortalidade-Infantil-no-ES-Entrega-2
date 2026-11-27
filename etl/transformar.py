"""
ETAPA T - Transformacao

Le os arquivos de dados/staging (recorte do ES) e monta as tabelas do modelo
estrela, salvando em dados/processados:

  dim_tempo, dim_municipio, dim_sexo, dim_mae, dim_parto, dim_bebe,
  dim_idade_obito, fato_nascimento, fato_obito_infantil

Principais transformacoes (ver docs/transformacoes.md):
  - padronizar codigo do municipio em 6 digitos (IBGE tem 7)
  - converter datas ddmmaaaa -> ano/mes
  - SEXO vem como M/F em alguns anos e 1/2 em outros -> unificado
  - codigos numericos (escolaridade, raca, parto...) -> descricao
  - variaveis continuas (idade da mae, peso) -> faixas
  - IDADE do SIM (codificada em 3 digitos) -> dias de vida -> componente
  - criar flags 0/1 (cesarea, 7+ consultas, mae adolescente, baixo peso, prematuro)
  - remover duplicados
"""
import json

import numpy as np
import pandas as pd

import config
from log import get_logger

log = get_logger("transformar")

# ---------------------------------------------------------------------------
# dicionarios de codigos (tirados dos dicionarios de dados do SINASC e do SIM)
# ---------------------------------------------------------------------------
MAP_SEXO = {"1": "Masculino", "M": "Masculino", "2": "Feminino", "F": "Feminino"}
SK_SEXO = {"Masculino": 1, "Feminino": 2, "Ignorado": 0}

MAP_ESCOLARIDADE = {"1": "Nenhuma", "2": "1 a 3 anos", "3": "4 a 7 anos",
                    "4": "8 a 11 anos", "5": "12 anos ou mais"}
MAP_RACA = {"1": "Branca", "2": "Preta", "3": "Amarela", "4": "Parda", "5": "Indigena"}
MAP_PARTO = {"1": "Vaginal", "2": "Cesareo"}
MAP_CONSULTAS = {"1": "Nenhuma", "2": "1 a 3", "3": "4 a 6", "4": "7 ou mais"}
MAP_GESTACAO = {"1": "Menos de 22 semanas", "2": "22 a 27 semanas", "3": "28 a 31 semanas",
                "4": "32 a 36 semanas", "5": "37 a 41 semanas", "6": "42 semanas ou mais"}

NOME_MES = {1: "Janeiro", 2: "Fevereiro", 3: "Marco", 4: "Abril", 5: "Maio", 6: "Junho",
            7: "Julho", 8: "Agosto", 9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"}

IGN = "Ignorado"


def limpar(s):
    """tira espacos e transforma vazio em NaN"""
    return s.astype(str).str.strip().replace({"": np.nan, "nan": np.nan, "None": np.nan})


def mapear(s, dic, padrao=IGN):
    return limpar(s).map(dic).fillna(padrao)


def faixa_idade_mae(idade):
    idade = pd.to_numeric(idade, errors="coerce")
    bins = [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 200]
    labels = ["10 a 14 anos", "15 a 19 anos", "20 a 24 anos", "25 a 29 anos", "30 a 34 anos",
              "35 a 39 anos", "40 a 44 anos", "45 a 49 anos", "50 a 54 anos",
              "55 anos ou mais (verificar)"]
    # 99 = ignorado no SINASC
    idade = idade.where(idade != 99)
    faixa = pd.cut(idade, bins=bins, labels=labels, right=False)
    return faixa.astype(object).fillna(IGN)


def faixa_peso(peso):
    peso = pd.to_numeric(peso, errors="coerce")
    peso = peso.where((peso > 0) & (peso < 9999))
    bins = [0, 1500, 2500, 4000, 99999]
    labels = ["Menos de 1500 g", "1500 a 2499 g", "2500 a 3999 g", "4000 g ou mais"]
    return pd.cut(peso, bins=bins, labels=labels, right=False).astype(object).fillna(IGN)


def data_para_ano_mes(s):
    d = pd.to_datetime(limpar(s).str.zfill(8), format="%d%m%Y", errors="coerce")
    return d.dt.year, d.dt.month


def municipio_6(s):
    return limpar(s).str[:6]


def criar_sk(df, colunas, nome_sk):
    """Cria uma dimensao com as combinacoes distintas de 'colunas' e devolve (dim, df com sk)."""
    dim = df[colunas].drop_duplicates().sort_values(colunas).reset_index(drop=True)
    dim.insert(0, nome_sk, range(1, len(dim) + 1))
    df = df.merge(dim, on=colunas, how="left")
    return dim, df


# ---------------------------------------------------------------------------
# dimensoes "fixas"
# ---------------------------------------------------------------------------
def montar_dim_tempo():
    linhas = []
    for ano in config.ANOS:
        for mes in range(1, 13):
            if ano < 2020:
                pandemia = "Antes"
            elif ano <= 2021:
                pandemia = "Pandemia (2020-2021)"
            else:
                pandemia = "Depois"
            linhas.append({"sk_tempo": ano * 100 + mes, "ano": ano, "mes": mes,
                           "nome_mes": NOME_MES[mes], "trimestre": (mes - 1) // 3 + 1,
                           "periodo_pandemia": pandemia})
    return pd.DataFrame(linhas)


def montar_dim_municipio():
    dados = json.loads((config.PASTA_BRUTOS / "ibge_municipios_es.json").read_text(encoding="utf-8"))
    linhas = []
    for m in dados:
        cod7 = str(m["id"])
        linhas.append({
            "cod_municipio": cod7[:6],
            "cod_ibge": cod7,
            "nome": m["nome"],
            "regiao_imediata": m["regiao-imediata"]["nome"],
            "regiao_intermediaria": m["regiao-imediata"]["regiao-intermediaria"]["nome"],
            "uf": m["microrregiao"]["mesorregiao"]["UF"]["sigla"],
        })
    dim = pd.DataFrame(linhas).sort_values("nome").reset_index(drop=True)
    dim.insert(0, "sk_municipio", range(1, len(dim) + 1))
    # municipio ignorado (codigo 320000 aparece nas bases quando nao se sabe o municipio)
    ign = pd.DataFrame([{"sk_municipio": -1, "cod_municipio": "320000", "cod_ibge": None,
                         "nome": "Municipio ignorado - ES", "regiao_imediata": IGN,
                         "regiao_intermediaria": IGN, "uf": "ES"}])
    return pd.concat([dim, ign], ignore_index=True)


def montar_dim_sexo():
    return pd.DataFrame({"sk_sexo": [0, 1, 2], "sexo": ["Ignorado", "Masculino", "Feminino"]})


def montar_dim_idade_obito():
    return pd.DataFrame({
        "sk_idade_obito": [1, 2, 3],
        "faixa_dias": ["0 a 6 dias", "7 a 27 dias", "28 a 364 dias"],
        "componente": ["Neonatal precoce", "Neonatal tardio", "Pos-neonatal"],
    })


def sk_municipio(cod6, dim_mun):
    mapa = dict(zip(dim_mun["cod_municipio"], dim_mun["sk_municipio"]))
    sk = cod6.map(mapa)
    n_fora = sk.isna().sum()
    if n_fora:
        log.warning(f"{n_fora} registros com municipio fora da lista do IBGE -> 'Municipio ignorado'")
    return sk.fillna(-1).astype(int)


# ---------------------------------------------------------------------------
# SINASC -> fato_nascimento
# ---------------------------------------------------------------------------
def ler_staging(prefixo):
    partes = []
    for ano in config.ANOS:
        df = pd.read_csv(config.PASTA_STAGING / f"{prefixo}_es_{ano}.csv", sep=";", dtype=str)
        df["ANO_ARQUIVO"] = ano
        partes.append(df)
    return pd.concat(partes, ignore_index=True)


def transformar_nascimentos(dim_mun):
    df = ler_staging("sinasc")
    log.info(f"SINASC staging: {len(df):,} linhas, {df.shape[1]} colunas")

    # duplicados: no inicio usavamos o NUMERODN, mas ele so existe em 2014 e 2015
    # (de 2016 em diante vem CONTADOR, que se repete em 2016). Entao comparamos a linha inteira.
    antes = len(df)
    df = df.drop_duplicates()
    log.info(f"SINASC: {antes - len(df)} duplicados removidos")

    out = pd.DataFrame()
    ano, mes = data_para_ano_mes(df["DTNASC"])
    sem_data = ano.isna().sum()
    if sem_data:
        log.warning(f"SINASC: {sem_data} sem data valida, usando ano do arquivo e mes 1")
    out["ano"] = ano.fillna(df["ANO_ARQUIVO"]).astype(int)
    out["mes"] = mes.fillna(1).astype(int)
    out["sk_tempo"] = out["ano"] * 100 + out["mes"]

    out["sk_municipio"] = sk_municipio(municipio_6(df["CODMUNRES"]), dim_mun)
    out["sk_sexo"] = mapear(df["SEXO"], MAP_SEXO).map(SK_SEXO)

    # mae
    out["faixa_idade"] = faixa_idade_mae(df["IDADEMAE"])
    out["escolaridade"] = mapear(df["ESCMAE"], MAP_ESCOLARIDADE)
    out["raca_cor"] = mapear(df["RACACORMAE"], MAP_RACA, "Ignorada")
    # parto
    out["tipo_parto"] = mapear(df["PARTO"], MAP_PARTO)
    out["faixa_consultas"] = mapear(df["CONSULTAS"], MAP_CONSULTAS)
    # bebe
    out["faixa_peso"] = faixa_peso(df["PESO"])
    out["faixa_semanas"] = mapear(df["GESTACAO"], MAP_GESTACAO)

    # medidas (flags 0/1)
    idade_mae = pd.to_numeric(df["IDADEMAE"], errors="coerce")
    peso = pd.to_numeric(df["PESO"], errors="coerce")
    out["qtd_nascimento"] = 1
    out["cesarea"] = (out["tipo_parto"] == "Cesareo").astype(int)
    out["sete_mais_consultas"] = (out["faixa_consultas"] == "7 ou mais").astype(int)
    out["mae_adolescente"] = idade_mae.between(10, 19).astype(int)
    out["baixo_peso"] = ((peso > 0) & (peso < 2500)).astype(int)
    out["prematuro"] = limpar(df["GESTACAO"]).isin(["1", "2", "3", "4"]).astype(int)

    n_55 = (out["faixa_idade"] == "55 anos ou mais (verificar)").sum()
    log.info(f"SINASC: {n_55} nascimentos com mae de 55+ anos (marcados, nao apagados)")

    # so o periodo do trabalho
    fora = ~out["ano"].between(config.ANO_INICIO, config.ANO_FIM)
    if fora.any():
        log.warning(f"SINASC: {fora.sum()} registros com ano fora de 2014-2023 removidos")
        out = out[~fora]

    dim_mae, out = criar_sk(out, ["faixa_idade", "escolaridade", "raca_cor"], "sk_mae")
    dim_parto, out = criar_sk(out, ["tipo_parto", "faixa_consultas"], "sk_parto")
    dim_bebe, out = criar_sk(out, ["faixa_peso", "faixa_semanas"], "sk_bebe")

    fato = out[["sk_tempo", "sk_municipio", "sk_sexo", "sk_mae", "sk_parto", "sk_bebe",
                "qtd_nascimento", "cesarea", "sete_mais_consultas", "mae_adolescente",
                "baixo_peso", "prematuro"]]
    return fato, dim_mae, dim_parto, dim_bebe


# ---------------------------------------------------------------------------
# SIM -> fato_obito_infantil
# ---------------------------------------------------------------------------
def idade_em_dias(idade):
    """IDADE do SIM: 1o digito e a unidade, os outros 2 o valor.
    0 = minutos, 1 = horas, 2 = dias, 3 = meses, 4 = anos"""
    idade = limpar(idade).str.zfill(3)
    unidade = idade.str[0]
    valor = pd.to_numeric(idade.str[1:], errors="coerce")
    dias = pd.Series(np.nan, index=idade.index)
    dias[unidade.isin(["0", "1"])] = 0
    dias[unidade == "2"] = valor
    dias[unidade == "3"] = valor * 30
    dias[idade == "400"] = 364  # "0 anos": joga no pos-neonatal
    return dias


def transformar_obitos(dim_mun):
    df = ler_staging("sim")
    log.info(f"SIM staging: {len(df):,} linhas, {df.shape[1]} colunas")
    antes = len(df)
    df = df.drop_duplicates()
    log.info(f"SIM: {antes - len(df)} duplicados removidos")

    out = pd.DataFrame()
    ano, mes = data_para_ano_mes(df["DTOBITO"])
    out["ano"] = ano.fillna(df["ANO_ARQUIVO"]).astype(int)
    out["mes"] = mes.fillna(1).astype(int)
    out["sk_tempo"] = out["ano"] * 100 + out["mes"]
    out["sk_municipio"] = sk_municipio(municipio_6(df["CODMUNRES"]), dim_mun)
    out["sk_sexo"] = mapear(df["SEXO"], MAP_SEXO).map(SK_SEXO)

    dias = idade_em_dias(df["IDADE"])
    out["sk_idade_obito"] = np.select([dias <= 6, dias <= 27], [1, 2], default=3)
    out["qtd_obito"] = 1

    fora = ~out["ano"].between(config.ANO_INICIO, config.ANO_FIM)
    if fora.any():
        log.warning(f"SIM: {fora.sum()} registros com ano fora de 2014-2023 removidos")
        out = out[~fora]

    return out[["sk_tempo", "sk_municipio", "sk_sexo", "sk_idade_obito", "qtd_obito"]]


def salvar(df, nome):
    caminho = config.PASTA_PROCESSADOS / f"{nome}.csv"
    df.to_csv(caminho, sep=";", index=False, encoding="utf-8")
    log.info(f"{nome}: {len(df):,} linhas -> {caminho.name}")


def transformar():
    dim_tempo = montar_dim_tempo()
    dim_mun = montar_dim_municipio()
    dim_sexo = montar_dim_sexo()
    dim_idade = montar_dim_idade_obito()

    fato_nasc, dim_mae, dim_parto, dim_bebe = transformar_nascimentos(dim_mun)
    fato_obito = transformar_obitos(dim_mun)

    salvar(dim_tempo, "dim_tempo")
    salvar(dim_mun, "dim_municipio")
    salvar(dim_sexo, "dim_sexo")
    salvar(dim_mae, "dim_mae")
    salvar(dim_parto, "dim_parto")
    salvar(dim_bebe, "dim_bebe")
    salvar(dim_idade, "dim_idade_obito")
    salvar(fato_nasc, "fato_nascimento")
    salvar(fato_obito, "fato_obito_infantil")


if __name__ == "__main__":
    transformar()
