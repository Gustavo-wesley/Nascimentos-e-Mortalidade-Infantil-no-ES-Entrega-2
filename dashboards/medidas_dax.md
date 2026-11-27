# Medidas DAX

As taxas não ficam guardadas no DW: elas são calculadas aqui somando as medidas 0/1 das fatos, assim funcionam em qualquer nível de agregação (município, região, estado, mês, ano).

## Contagens

```dax
Nascidos Vivos = SUM ( fato_nascimento[qtd_nascimento] )

Obitos Infantis = SUM ( fato_obito_infantil[qtd_obito] )
```

## KPIs da Entrega 1

```dax
% Cesareas =
DIVIDE (
    SUM ( fato_nascimento[cesarea] ),
    CALCULATE ( [Nascidos Vivos], dim_parto[tipo_parto] <> "Ignorado" )
)

% 7+ Consultas =
DIVIDE (
    SUM ( fato_nascimento[sete_mais_consultas] ),
    CALCULATE ( [Nascidos Vivos], dim_parto[faixa_consultas] <> "Ignorado" )
)

% Maes Adolescentes =
DIVIDE ( SUM ( fato_nascimento[mae_adolescente] ), [Nascidos Vivos] )

% Baixo Peso =
DIVIDE (
    SUM ( fato_nascimento[baixo_peso] ),
    CALCULATE ( [Nascidos Vivos], dim_bebe[faixa_peso] <> "Ignorado" )
)

% Prematuros =
DIVIDE (
    SUM ( fato_nascimento[prematuro] ),
    CALCULATE ( [Nascidos Vivos], dim_bebe[faixa_semanas] <> "Ignorado" )
)

Taxa Mortalidade Infantil =
DIVIDE ( [Obitos Infantis], [Nascidos Vivos] ) * 1000
```

> Formatar as medidas `%` como porcentagem com 1 casa decimal e a TMI como número decimal com 1 casa.

## Comparações entre períodos

```dax
Ano Selecionado = MAX ( dim_tempo[ano] )

Nascidos 2014 =
CALCULATE ( [Nascidos Vivos], dim_tempo[ano] = 2014, REMOVEFILTERS ( dim_tempo ) )

Var % Nascidos vs 2014 =
DIVIDE ( [Nascidos Vivos] - [Nascidos 2014], [Nascidos 2014] )

Nascidos Ano Anterior =
CALCULATE (
    [Nascidos Vivos],
    REMOVEFILTERS ( dim_tempo ),
    dim_tempo[ano] = [Ano Selecionado] - 1
)

Var % Nascidos vs Ano Anterior =
DIVIDE ( [Nascidos Vivos] - [Nascidos Ano Anterior], [Nascidos Ano Anterior] )

TMI 2014 =
CALCULATE ( [Taxa Mortalidade Infantil], dim_tempo[ano] = 2014, REMOVEFILTERS ( dim_tempo ) )

Dif TMI vs 2014 = [Taxa Mortalidade Infantil] - [TMI 2014]

% 7+ Consultas 2014 =
CALCULATE ( [% 7+ Consultas], dim_tempo[ano] = 2014, REMOVEFILTERS ( dim_tempo ) )

Dif p.p. 7+ Consultas vs 2014 = ( [% 7+ Consultas] - [% 7+ Consultas 2014] ) * 100
```

## Mortalidade por componente

```dax
Obitos Neonatal Precoce =
CALCULATE ( [Obitos Infantis], dim_idade_obito[componente] = "Neonatal precoce" )

% Obitos 1a Semana = DIVIDE ( [Obitos Neonatal Precoce], [Obitos Infantis] )

Taxa Neonatal Precoce = DIVIDE ( [Obitos Neonatal Precoce], [Nascidos Vivos] ) * 1000
```

## Evitar distorção em municípios pequenos

Um município com 30 nascimentos e 1 óbito fica com TMI de 33 por mil, o que distorce o ranking.

```dax
TMI (min. 500 nasc.) =
IF ( [Nascidos Vivos] >= 500, [Taxa Mortalidade Infantil] )
```
