# Validacao da carga do DW

Gerado em 26/11/2026 23:40 por `etl/validar.py`.

## 1. Linhas carregadas x arquivos processados

| Tabela | CSV processado | DW | OK |
|---|---:|---:|:-:|
| dim_tempo | 120 | 120 | sim |
| dim_municipio | 79 | 79 | sim |
| dim_sexo | 3 | 3 | sim |
| dim_mae | 262 | 262 | sim |
| dim_parto | 15 | 15 | sim |
| dim_bebe | 32 | 32 | sim |
| dim_idade_obito | 3 | 3 | sim |
| fato_nascimento | 544,551 | 544,551 | sim |
| fato_obito_infantil | 5,972 | 5,972 | sim |

## 2. Integridade referencial

- nascimentos com municipio ignorado: **4**
- obitos com municipio ignorado: **6**
- nascimentos com sexo ignorado: **69**
- municipios do ES sem nenhum nascimento: **0**
- FKs orfas: 0 (garantido pelas constraints FOREIGN KEY do PostgreSQL, a carga falharia se tivesse)

## 3. KPIs do ES por ano (calculados no DW)

| Ano | nascidos_vivos | obitos_infantis | taxa_mort_infantil | pct_cesarea | pct_7_consultas | pct_mae_adolescente | pct_baixo_peso | pct_prematuro |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2014 | 56,548.0 | 639.0 | 11.3 | 66.8 | 67.0 | 17.7 | 7.8 | 9.7 |
| 2015 | 56,922.0 | 650.0 | 11.4 | 63.1 | 68.5 | 16.8 | 7.9 | 9.4 |
| 2016 | 53,413.0 | 624.0 | 11.7 | 62.3 | 69.7 | 16.1 | 7.8 | 9.5 |
| 2017 | 55,846.0 | 596.0 | 10.7 | 61.7 | 68.5 | 14.7 | 7.8 | 9.1 |
| 2018 | 56,721.0 | 600.0 | 10.6 | 61.5 | 69.9 | 13.7 | 8.3 | 9.7 |
| 2019 | 54,925.0 | 585.0 | 10.7 | 60.0 | 72.2 | 13.2 | 8.0 | 9.5 |
| 2020 | 53,767.0 | 525.0 | 9.8 | 60.2 | 70.9 | 12.7 | 8.0 | 9.5 |
| 2021 | 52,493.0 | 590.0 | 11.2 | 60.2 | 72.8 | 12.4 | 8.3 | 10.1 |
| 2022 | 51,729.0 | 558.0 | 10.8 | 60.6 | 74.1 | 11.0 | 9.0 | 10.5 |
| 2023 | 52,187.0 | 605.0 | 11.6 | 61.1 | 75.7 | 10.6 | 9.3 | 10.7 |

## 4. Comparacao com o TabNet (valores da Entrega 1)

| Ano | KPI | TabNet | DW | Diferenca |
|---|---|---:|---:|---:|
| 2014 | nascidos_vivos | 56548 | 56548 | +0.0 |
| 2014 | pct_cesarea | 66.8 | 66.8 | +0.0 |
| 2014 | pct_7_consultas | 67.0 | 67 | +0.0 |
| 2014 | pct_mae_adolescente | 17.7 | 17.7 | +0.0 |
| 2014 | pct_baixo_peso | 7.8 | 7.8 | +0.0 |
| 2014 | pct_prematuro | 9.7 | 9.7 | +0.0 |
| 2014 | taxa_mort_infantil | 11.3 | 11.3 | +0.0 |
| 2023 | nascidos_vivos | 52187 | 52187 | +0.0 |
| 2023 | pct_cesarea | 61.1 | 61.1 | +0.0 |
| 2023 | pct_7_consultas | 75.7 | 75.7 | +0.0 |
| 2023 | pct_mae_adolescente | 10.6 | 10.6 | +0.0 |
| 2023 | pct_baixo_peso | 9.3 | 9.3 | +0.0 |
| 2023 | pct_prematuro | 10.7 | 10.7 | +0.0 |
| 2023 | taxa_mort_infantil | 11.6 | 11.6 | +0.0 |

Total 2014-2023: nascimentos DW = 544,551 (TabNet 544,570, dif -19); obitos infantis DW = 5,972 (TabNet 5,972, dif +0).
