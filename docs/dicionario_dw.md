# Dicionário do Data Warehouse (schema `dw`)

## Fatos

### fato_nascimento — 544.551 linhas
Grão: 1 nascido vivo de mãe residente no ES (2014–2023).

| Coluna | Tipo | Descrição | Origem (SINASC) |
|---|---|---|---|
| id_nascimento | bigserial | identificador da linha | gerado na carga |
| sk_tempo | int | FK dim_tempo (AAAAMM do nascimento) | DTNASC |
| sk_municipio | int | FK dim_municipio (residência da mãe) | CODMUNRES |
| sk_sexo | smallint | FK dim_sexo | SEXO |
| sk_mae | int | FK dim_mae | IDADEMAE, ESCMAE, RACACORMAE |
| sk_parto | int | FK dim_parto | PARTO, CONSULTAS |
| sk_bebe | int | FK dim_bebe | PESO, GESTACAO |
| qtd_nascimento | smallint | sempre 1 | — |
| cesarea | smallint | 1 se PARTO = 2 | PARTO |
| sete_mais_consultas | smallint | 1 se CONSULTAS = 4 (7 ou mais) | CONSULTAS |
| mae_adolescente | smallint | 1 se 10 ≤ IDADEMAE ≤ 19 | IDADEMAE |
| baixo_peso | smallint | 1 se 0 < PESO < 2500 | PESO |
| prematuro | smallint | 1 se GESTACAO entre 1 e 4 (< 37 semanas) | GESTACAO |

### fato_obito_infantil — 5.972 linhas
Grão: 1 óbito de menor de 1 ano residente no ES (2014–2023).

| Coluna | Tipo | Descrição | Origem (SIM) |
|---|---|---|---|
| id_obito | bigserial | identificador da linha | gerado na carga |
| sk_tempo | int | FK dim_tempo (AAAAMM do óbito) | DTOBITO |
| sk_municipio | int | FK dim_municipio (residência) | CODMUNRES |
| sk_sexo | smallint | FK dim_sexo | SEXO |
| sk_idade_obito | smallint | FK dim_idade_obito | IDADE |
| qtd_obito | smallint | sempre 1 | — |

## Dimensões

| Tabela | Linhas | Colunas | Hierarquia |
|---|---:|---|---|
| dim_tempo | 120 | sk_tempo (AAAAMM), ano, mes, nome_mes, trimestre, periodo_pandemia | Ano › Mês |
| dim_municipio | 79 | sk_municipio, cod_municipio (6 díg.), cod_ibge (7 díg.), nome, regiao_imediata, regiao_intermediaria, uf | UF › Região intermediária › Região imediata › Município |
| dim_sexo | 3 | sk_sexo (0 Ignorado, 1 Masculino, 2 Feminino), sexo | — |
| dim_mae | 262 | sk_mae, faixa_idade, escolaridade, raca_cor | — |
| dim_parto | 15 | sk_parto, tipo_parto, faixa_consultas | — |
| dim_bebe | 32 | sk_bebe, faixa_peso, faixa_semanas | — |
| dim_idade_obito | 3 | sk_idade_obito, faixa_dias, componente | Componente › Faixa |

Observações:
- `dim_municipio` tem os 78 municípios do IBGE + 1 linha "Município ignorado - ES" (sk = -1) para registros com código `320000` ou fora da lista.
- `dim_mae`, `dim_parto` e `dim_bebe` guardam só as combinações de atributos que aparecem nos dados (por isso 262 linhas e não todas as combinações possíveis).
- `periodo_pandemia`: "Antes" (2014–2019), "Pandemia (2020-2021)", "Depois" (2022–2023).

### Valores das faixas
| Atributo | Valores |
|---|---|
| faixa_idade | 10 a 14, 15 a 19, 20 a 24, 25 a 29, 30 a 34, 35 a 39, 40 a 44, 45 a 49, 50 a 54 anos, 55 anos ou mais (verificar), Ignorado |
| escolaridade | Nenhuma, 1 a 3 anos, 4 a 7 anos, 8 a 11 anos, 12 anos ou mais, Ignorado |
| raca_cor | Branca, Preta, Amarela, Parda, Indigena, Ignorada |
| tipo_parto | Vaginal, Cesareo, Ignorado |
| faixa_consultas | Nenhuma, 1 a 3, 4 a 6, 7 ou mais, Ignorado |
| faixa_peso | Menos de 1500 g, 1500 a 2499 g, 2500 a 3999 g, 4000 g ou mais, Ignorado |
| faixa_semanas | Menos de 22, 22 a 27, 28 a 31, 32 a 36, 37 a 41, 42 semanas ou mais, Ignorado |
| componente / faixa_dias | Neonatal precoce (0 a 6 dias), Neonatal tardio (7 a 27 dias), Pos-neonatal (28 a 364 dias) |

## Outras tabelas e views
| Objeto | Descrição |
|---|---|
| controle_carga | uma linha por tabela a cada execução do ETL (data e nº de linhas) |
| vw_kpi_municipio_ano | todos os KPIs por município e ano |
| vw_kpi_es_ano | KPIs do estado por ano (usada na validação) |
