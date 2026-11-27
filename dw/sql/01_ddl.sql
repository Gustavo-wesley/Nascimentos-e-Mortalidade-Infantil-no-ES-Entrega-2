-- =====================================================================
-- DW Nascimentos e Mortalidade Infantil no ES (2014-2023)
-- Modelo estrela com duas tabelas fato e dimensoes compartilhadas
-- (mesmo modelo apresentado na Entrega 1)
-- =====================================================================

DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;
SET search_path TO dw;

-- ---------------------------------------------------------------------
-- Dimensoes compartilhadas
-- ---------------------------------------------------------------------
CREATE TABLE dim_tempo (
    sk_tempo     INTEGER PRIMARY KEY,      -- formato AAAAMM (ex: 201401)
    ano          SMALLINT NOT NULL,
    mes          SMALLINT NOT NULL,
    nome_mes     VARCHAR(10) NOT NULL,
    trimestre    SMALLINT NOT NULL,
    periodo_pandemia VARCHAR(20) NOT NULL  -- 'Antes', 'Pandemia (2020-2021)', 'Depois'
);

CREATE TABLE dim_municipio (
    sk_municipio          INTEGER PRIMARY KEY,
    cod_municipio         CHAR(6) NOT NULL UNIQUE,   -- codigo usado no SINASC/SIM
    cod_ibge              CHAR(7),                    -- codigo IBGE completo
    nome                  VARCHAR(80) NOT NULL,
    regiao_imediata       VARCHAR(120),
    regiao_intermediaria  VARCHAR(80),
    uf                    CHAR(2) NOT NULL
);

CREATE TABLE dim_sexo (
    sk_sexo  SMALLINT PRIMARY KEY,
    sexo     VARCHAR(15) NOT NULL
);

-- ---------------------------------------------------------------------
-- Dimensoes do nascimento
-- ---------------------------------------------------------------------
CREATE TABLE dim_mae (
    sk_mae        INTEGER PRIMARY KEY,
    faixa_idade   VARCHAR(30) NOT NULL,
    escolaridade  VARCHAR(30) NOT NULL,
    raca_cor      VARCHAR(20) NOT NULL
);

CREATE TABLE dim_parto (
    sk_parto         INTEGER PRIMARY KEY,
    tipo_parto       VARCHAR(15) NOT NULL,
    faixa_consultas  VARCHAR(20) NOT NULL
);

CREATE TABLE dim_bebe (
    sk_bebe        INTEGER PRIMARY KEY,
    faixa_peso     VARCHAR(25) NOT NULL,
    faixa_semanas  VARCHAR(25) NOT NULL
);

-- ---------------------------------------------------------------------
-- Dimensao do obito
-- ---------------------------------------------------------------------
CREATE TABLE dim_idade_obito (
    sk_idade_obito  SMALLINT PRIMARY KEY,
    faixa_dias      VARCHAR(20) NOT NULL,
    componente      VARCHAR(25) NOT NULL
);

-- ---------------------------------------------------------------------
-- Fatos
-- ---------------------------------------------------------------------
-- grao: 1 nascido vivo de mae residente no ES
CREATE TABLE fato_nascimento (
    id_nascimento        BIGSERIAL PRIMARY KEY,
    sk_tempo             INTEGER  NOT NULL REFERENCES dim_tempo(sk_tempo),
    sk_municipio         INTEGER  NOT NULL REFERENCES dim_municipio(sk_municipio),
    sk_sexo              SMALLINT NOT NULL REFERENCES dim_sexo(sk_sexo),
    sk_mae               INTEGER  NOT NULL REFERENCES dim_mae(sk_mae),
    sk_parto             INTEGER  NOT NULL REFERENCES dim_parto(sk_parto),
    sk_bebe              INTEGER  NOT NULL REFERENCES dim_bebe(sk_bebe),
    qtd_nascimento       SMALLINT NOT NULL DEFAULT 1,
    cesarea              SMALLINT NOT NULL,   -- 0/1
    sete_mais_consultas  SMALLINT NOT NULL,   -- 0/1
    mae_adolescente      SMALLINT NOT NULL,   -- 0/1 (10 a 19 anos)
    baixo_peso           SMALLINT NOT NULL,   -- 0/1 (< 2500 g)
    prematuro            SMALLINT NOT NULL    -- 0/1 (< 37 semanas)
);

-- grao: 1 obito de menor de 1 ano residente no ES
CREATE TABLE fato_obito_infantil (
    id_obito        BIGSERIAL PRIMARY KEY,
    sk_tempo        INTEGER  NOT NULL REFERENCES dim_tempo(sk_tempo),
    sk_municipio    INTEGER  NOT NULL REFERENCES dim_municipio(sk_municipio),
    sk_sexo         SMALLINT NOT NULL REFERENCES dim_sexo(sk_sexo),
    sk_idade_obito  SMALLINT NOT NULL REFERENCES dim_idade_obito(sk_idade_obito),
    qtd_obito       SMALLINT NOT NULL DEFAULT 1
);

-- indices pras consultas do BI
CREATE INDEX ix_fn_tempo ON fato_nascimento(sk_tempo);
CREATE INDEX ix_fn_mun   ON fato_nascimento(sk_municipio);
CREATE INDEX ix_fo_tempo ON fato_obito_infantil(sk_tempo);
CREATE INDEX ix_fo_mun   ON fato_obito_infantil(sk_municipio);

-- tabela de controle das cargas (registro de cada execucao do ETL)
CREATE TABLE controle_carga (
    id_carga      SERIAL PRIMARY KEY,
    data_carga    TIMESTAMP NOT NULL DEFAULT now(),
    tabela        VARCHAR(40) NOT NULL,
    linhas        INTEGER NOT NULL
);
