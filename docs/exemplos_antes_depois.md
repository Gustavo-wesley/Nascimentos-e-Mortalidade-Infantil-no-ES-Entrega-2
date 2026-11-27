# Exemplos de dados antes e depois do ETL

Gerado por `etl/exemplos.py`. Mostra as mesmas linhas no dado bruto (recorte do ES em `dados/staging`) e depois de carregadas no DW (fato + dimensoes).


## SINASC 2014 - antes (bruto, 64 colunas, mostrando 10 de interesse)

|   DTNASC |   CODMUNRES | SEXO   |   IDADEMAE |   ESCMAE |   RACACORMAE |   PARTO |   CONSULTAS |   GESTACAO |   PESO |
|---------:|------------:|:-------|-----------:|---------:|-------------:|--------:|------------:|-----------:|-------:|
| 07012014 |      320500 | M      |         23 |        4 |            4 |       2 |           3 |          5 |   2970 |
| 20022014 |      320490 | F      |         27 |        5 |            1 |       2 |           3 |          5 |   3415 |
| 17042014 |      320405 | M      |         37 |        4 |            2 |       2 |           4 |          5 |   3520 |

## SINASC 2023 - antes (bruto, 62 colunas, mostrando 10 de interesse)

|   DTNASC |   CODMUNRES |   SEXO |   IDADEMAE |   ESCMAE |   RACACORMAE |   PARTO |   CONSULTAS |   GESTACAO |   PESO |
|---------:|------------:|-------:|-----------:|---------:|-------------:|--------:|------------:|-----------:|-------:|
| 13062023 |      320530 |      2 |         32 |        4 |            4 |       1 |           1 |          4 |   2918 |
| 28022023 |      320455 |      2 |         27 |        5 |            4 |       1 |           3 |          5 |   3825 |
| 10032023 |      320320 |      1 |         24 |        4 |            1 |       1 |           4 |          5 |   2960 |

## SINASC - depois (fato_nascimento + dimensoes)

As 3 primeiras linhas sao as de 2014 acima e as 3 ultimas as de 2023.

|   id_nascimento |   ano | nome_mes   |   cod_municipio | municipio             | regiao_imediata                                                  | sexo      | faixa_idade   | escolaridade    | raca_cor   | tipo_parto   | faixa_consultas   | faixa_peso    | faixa_semanas   |   cesarea |   sete_mais_consultas |   mae_adolescente |   baixo_peso |   prematuro |
|----------------:|------:|:-----------|----------------:|:----------------------|:-----------------------------------------------------------------|:----------|:--------------|:----------------|:-----------|:-------------|:------------------|:--------------|:----------------|----------:|----------------------:|------------------:|-------------:|------------:|
|               1 |  2014 | Janeiro    |          320500 | Serra                 | Vitória                                                          | Masculino | 20 a 24 anos  | 8 a 11 anos     | Parda      | Cesareo      | 4 a 6             | 2500 a 3999 g | 37 a 41 semanas |         1 |                     0 |                 0 |            0 |           0 |
|               2 |  2014 | Fevereiro  |          320490 | São Mateus            | São Mateus                                                       | Feminino  | 25 a 29 anos  | 12 anos ou mais | Branca     | Cesareo      | 4 a 6             | 2500 a 3999 g | 37 a 41 semanas |         1 |                     0 |                 0 |            0 |           0 |
|               3 |  2014 | Abril      |          320405 | Pedro Canário         | São Mateus                                                       | Masculino | 35 a 39 anos  | 8 a 11 anos     | Preta      | Cesareo      | 7 ou mais         | 2500 a 3999 g | 37 a 41 semanas |         1 |                     1 |                 0 |            0 |           0 |
|          492365 |  2023 | Junho      |          320530 | Vitória               | Vitória                                                          | Feminino  | 30 a 34 anos  | 8 a 11 anos     | Parda      | Vaginal      | Nenhuma           | 2500 a 3999 g | 32 a 36 semanas |         0 |                     0 |                 0 |            0 |           1 |
|          492366 |  2023 | Fevereiro  |          320455 | Santa Maria de Jetibá | Afonso Cláudio - Venda Nova do Imigrante - Santa Maria de Jetibá | Feminino  | 25 a 29 anos  | 12 anos ou mais | Parda      | Vaginal      | 4 a 6             | 2500 a 3999 g | 37 a 41 semanas |         0 |                     0 |                 0 |            0 |           0 |
|          492367 |  2023 | Marco      |          320320 | Linhares              | Linhares                                                         | Masculino | 20 a 24 anos  | 8 a 11 anos     | Branca     | Vaginal      | 7 ou mais         | 2500 a 3999 g | 37 a 41 semanas |         0 |                     1 |                 0 |            0 |           0 |

## SIM 2023 - antes (bruto, 86 colunas, mostrando 5 de interesse)

|   DTOBITO |   CODMUNRES |   SEXO |   IDADE | CAUSABAS   |
|----------:|------------:|-------:|--------:|:-----------|
|   1012023 |      320500 |      1 |     303 | Q059       |
|   1012023 |      320460 |      2 |     203 | Q339       |
|   2012023 |      320520 |      2 |     307 | B342       |

## SIM 2023 - depois (fato_obito_infantil + dimensoes)

IDADE `2xx` = dias, `3xx` = meses, `0xx`/`1xx` = minutos/horas (0 dias).

|   id_obito |   ano | nome_mes   | municipio    | sexo      | faixa_dias    | componente       |
|-----------:|------:|:-----------|:-------------|:----------|:--------------|:-----------------|
|       5368 |  2023 | Janeiro    | Serra        | Masculino | 28 a 364 dias | Pos-neonatal     |
|       5369 |  2023 | Janeiro    | Santa Teresa | Feminino  | 0 a 6 dias    | Neonatal precoce |
|       5370 |  2023 | Janeiro    | Vila Velha   | Feminino  | 28 a 364 dias | Pos-neonatal     |
