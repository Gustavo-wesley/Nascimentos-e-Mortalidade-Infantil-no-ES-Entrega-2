# Registro das transformações do ETL (Entrega 2)

Este documento registra o que o ETL faz com os dados em cada etapa, as decisões que tomamos e as dificuldades que apareceram.
O código está em `etl/` e cada arquivo corresponde a uma etapa.

## Visão geral do fluxo

```
OpenDataSUS (zip/CSV nacional)  ─┐
IBGE API de Localidades (JSON)  ─┼─> extrair.py ─> dados/brutos ─> dados/staging (só ES)
                                 │
                                 └─> transformar.py ─> dados/processados (dims e fatos em CSV)
                                                        └─> carregar.py ─> PostgreSQL (schema dw)
                                                                           └─> validar.py ─> docs/validacao_carga.md
```

Tempo de execução na nossa máquina: ~10 min com download e extração, ~1,5 min só transformação + carga (`python etl/main.py --sem-download`).

## 1. Extração (`etl/extrair.py`)

| # | O que foi feito | Por quê |
|---|---|---|
| E1 | Download dos 20 arquivos `.zip` (SINASC e SIM, 2014–2023) do bucket S3 do OpenDataSUS e do JSON de municípios do ES na API do IBGE | fontes definidas na Entrega 1 |
| E2 | Se o arquivo já existe em `dados/brutos`, não baixa de novo | deixar o processo reexecutável sem baixar 2 GB toda vez |
| E3 | Leitura do CSV direto de dentro do zip, em pedaços de 200 mil linhas (`chunksize`) | o SINASC nacional tem ~2,9 milhões de linhas por ano e não cabe bem na memória de uma vez |
| E4 | Filtro SINASC: `CODMUNRES` começando com `32` (mãe residente no ES) | recorte do trabalho |
| E5 | Filtro SIM: `CODMUNRES` começando com `32` **e** `IDADE` com unidade 0, 1, 2 ou 3 (minutos, horas, dias, meses) ou `400` | só óbitos de menores de 1 ano |
| E6 | Nomes de colunas convertidos para maiúsculo | o SINASC 2014/2015 vem com colunas em minúsculo e os outros anos em maiúsculo |
| E7 | Tratamento para arquivo sem cabeçalho (usa as colunas do ano anterior) | na Entrega 1 o SIM 2022 e 2023 vieram sem cabeçalho |

Resultado da extração:

| Ano | SINASC nacional | SINASC ES | SIM nacional | SIM ES < 1 ano |
|---|---:|---:|---:|---:|
| 2014 | 2.979.259 | 56.548 | 1.227.039 | 639 |
| 2015 | 2.786.525 | 56.922 | 1.264.175 | 650 |
| 2016 | 2.857.800 | 53.413 | 1.309.774 | 624 |
| 2017 | 2.923.535 | 55.846 | 1.312.663 | 596 |
| 2018 | 2.944.932 | 56.721 | 1.316.719 | 600 |
| 2019 | 2.849.146 | 54.925 | 1.349.801 | 585 |
| 2020 | 2.730.145 | 53.767 | 1.556.824 | 525 |
| 2021 | 2.677.101 | 52.493 | 1.832.649 | 590 |
| 2022 | 2.561.922 | 51.729 | 1.544.266 | 558 |
| 2023 | 2.537.576 | 52.187 | 1.465.610 | 605 |
| **Total** | **27.847.941** | **544.551** | **14.179.520** | **5.972** |

## 2. Transformação (`etl/transformar.py`)

| # | Transformação | Antes | Depois |
|---|---|---|---|
| T1 | Código do município padronizado em 6 dígitos | IBGE: `3205309` (7 díg.) | `320530` (igual ao SINASC/SIM) |
| T2 | Municípios não encontrados no IBGE vão para "Município ignorado - ES" (sk = -1) | `320000` | sk_municipio = -1 |
| T3 | Data convertida para ano e mês | `DTNASC = 07012014` / `DTOBITO = 1012023` (sem o zero à esquerda) | ano = 2014, mês = 1 (com `zfill(8)` antes) |
| T4 | Sexo unificado | `M`/`F`/`I` (2014–2015) e `1`/`2`/`0` (2016+) | Masculino / Feminino / Ignorado |
| T5 | Códigos viram descrição (dicionário do SINASC) | `ESCMAE=4`, `RACACORMAE=4`, `PARTO=2`, `CONSULTAS=4`, `GESTACAO=5` | 8 a 11 anos, Parda, Cesareo, 7 ou mais, 37 a 41 semanas |
| T6 | Idade da mãe em faixas de 5 anos; `99` = ignorado | `IDADEMAE=23` | 20 a 24 anos |
| T7 | Mães com 55 anos ou mais **marcadas, não apagadas** | `IDADEMAE=57` | faixa "55 anos ou mais (verificar)" (7 casos) |
| T8 | Peso em faixas; 0 ou 9999 = ignorado | `PESO=2970` | 2500 a 3999 g |
| T9 | IDADE do SIM convertida em dias de vida e depois em componente | `IDADE=203` (3 dias), `303` (3 meses) | Neonatal precoce (0–6), Neonatal tardio (7–27), Pós-neonatal (28–364) |
| T10 | Criação das medidas 0/1 | — | `cesarea`, `sete_mais_consultas`, `mae_adolescente` (10–19), `baixo_peso` (< 2500 g), `prematuro` (GESTACAO 1 a 4 = < 37 semanas) |
| T11 | Dimensões `dim_mae`, `dim_parto`, `dim_bebe` montadas com as combinações que aparecem nos dados, com chave substituta (sk) | — | 262, 15 e 32 linhas |
| T12 | Remoção de linhas duplicadas | — | 0 duplicados encontrados |
| T13 | Campos vazios / códigos 9 → "Ignorado" (não apagamos o registro) | `PARTO=9` ou vazio | tipo_parto = Ignorado |

### Valores ignorados que ficaram no DW (2014–2023)

| Campo | Registros "Ignorado" | % |
|---|---:|---:|
| Tipo de parto | 217 | 0,04% |
| Consultas de pré-natal | 1.103 | 0,20% |
| Semanas de gestação | 2.395 (1.164 só em 2015) | 0,44% |
| Peso | 9 | 0,00% |
| Escolaridade da mãe | 1.770 | 0,33% |
| Raça/cor da mãe | 7.451 | 1,37% |
| Sexo do bebê | 69 | 0,01% |
| Município (nascimento / óbito) | 4 / 6 | — |

Por isso os KPIs percentuais usam como denominador só os nascimentos **com a informação preenchida** (como já definido na Entrega 1).

## 3. Carga (`etl/carregar.py`)

- Cria o banco `dw_nascimentos_es` se não existir.
- Roda `dw/sql/01_ddl.sql`, que **apaga e recria** o schema `dw` → a carga é sempre completa (full load). Como são só 10 anos fechados, não vimos necessidade de carga incremental.
- Carrega as dimensões primeiro e depois as fatos (por causa das chaves estrangeiras), usando `COPY` do PostgreSQL.
- Cria as views `vw_kpi_municipio_ano` e `vw_kpi_es_ano` (`dw/sql/02_views.sql`).
- Registra cada carga na tabela `dw.controle_carga`.

## 4. Validação (`etl/validar.py`)

Resultado completo em [`validacao_carga.md`](validacao_carga.md). Resumo:

- linhas no DW = linhas nos CSVs processados em todas as tabelas;
- todos os KPIs de 2014 e 2023 **bateram exatamente** com o TabNet (slide 7 da Entrega 1);
- total de nascimentos 2014–2023: 544.551 no DW contra 544.570 do TabNet (19 a menos, 0,003%). O TabNet e o OpenDataSUS não são atualizados na mesma data, então aceitamos a diferença;
- total de óbitos infantis: 5.972, igual ao da Entrega 1.

## 5. Dificuldades encontradas e soluções

| Dificuldade | Solução |
|---|---|
| Os links do OpenDataSUS usados na Entrega 1 (`.../SINASC/csv/SINASC_2023.csv`) passaram a dar **403**. O portal mudou e a API CKAN não responde mais JSON | Achamos os novos links abrindo as páginas dos recursos: agora os arquivos são `.zip` (`SINASC_2023_csv.zip`) e 2014/2015 têm outro nome (`DNBR2014_csv.zip`). A função `url_sinasc()` trata isso |
| Arquivos nacionais grandes (~1,9 GB de zip no total, ~28 milhões de linhas só de SINASC) | Leitura em chunks direto do zip e filtro do ES logo na extração. O staging do ES ficou com 122 MB |
| Colunas mudam de ano pra ano (SINASC 61 a 67 colunas, minúsculas em 2014–2015) | Padronizamos para maiúsculo e usamos só as colunas que o modelo precisa |
| **Remoção de duplicados apagou 431 mil linhas** na primeira execução: usávamos `NUMERODN` como chave, mas ela só existe em 2014–2015; nos outros anos ficou nula e o pandas tratou todos os nulos como iguais | Passamos a comparar a linha inteira. Resultado: 0 duplicados |
| Carga falhou com `NotNullViolation` em `dim_bebe.faixa_peso`: no pandas 3, `astype(str)` mantém `NaN` em vez de virar `"nan"`, então o `replace("nan", ...)` não funcionava | Trocamos por `astype(object).fillna("Ignorado")` |
| SEXO com codificações diferentes (M/F e 1/2) | Dicionário único `MAP_SEXO` com as duas formas |
| `DTOBITO` às vezes vem sem o zero à esquerda (`1012023`) | `zfill(8)` antes de converter a data |
| SIM 2022 e 2023 sem cabeçalho (visto na Entrega 1) | Deixamos o tratamento no código, mas na versão atual do portal os arquivos já vieram com cabeçalho |
| Não dá pra ligar o óbito ao nascimento do mesmo bebê (já previsto na Entrega 1) | Taxa de mortalidade calculada por município/ano: Σ óbitos ÷ Σ nascidos vivos × 1000, juntando as duas estrelas pelas dimensões compartilhadas (tempo e município) |
