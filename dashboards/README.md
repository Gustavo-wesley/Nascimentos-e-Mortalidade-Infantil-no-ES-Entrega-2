# Dashboards (Entrega 3) – Power BI

Esta pasta guarda o arquivo do Power BI (`nascimentos_es.pbix`, **a ser criado no Power BI Desktop**) e o planejamento dos dashboards.
Cada dashboard responde a uma das 5 perguntas analíticas da Entrega 1.

## 1. Conectar o Power BI no DW

1. Power BI Desktop → **Obter dados** → **Banco de dados PostgreSQL**
2. Servidor: `localhost:5432` · Banco: `dw_nascimentos_es` · Modo: **Importar**
3. Usuário/senha: os mesmos do `.env` (padrão `postgres`/`postgres`)
4. Marcar todas as tabelas do schema `dw` (`dw.dim_*`, `dw.fato_*`). As views `vw_*` não precisam, foram feitas para conferência.

## 2. Relacionamentos (modelo estrela)

O Power BI costuma detectar sozinho pelos nomes `sk_*`. Conferir se ficou assim (todos 1:N, filtro em direção única):

| Dimensão | Coluna | Fato |
|---|---|---|
| dim_tempo | sk_tempo | fato_nascimento, fato_obito_infantil |
| dim_municipio | sk_municipio | fato_nascimento, fato_obito_infantil |
| dim_sexo | sk_sexo | fato_nascimento, fato_obito_infantil |
| dim_mae | sk_mae | fato_nascimento |
| dim_parto | sk_parto | fato_nascimento |
| dim_bebe | sk_bebe | fato_nascimento |
| dim_idade_obito | sk_idade_obito | fato_obito_infantil |

Hierarquias para criar:
- `dim_tempo`: Ano › Mês (ordenar `nome_mes` pela coluna `mes`)
- `dim_municipio`: UF › Região intermediária › Região imediata › Município
- `dim_idade_obito`: Componente › Faixa de dias

## 3. Medidas DAX

Criar uma tabela vazia `_Medidas` e colocar as medidas nela (arquivo [`medidas_dax.md`](medidas_dax.md)).

## 4. Os 5 dashboards

### Dashboard 1 – Nascimentos (Pergunta 1: os nascimentos estão caindo? onde a queda é maior?)
- Cartões: Nascidos vivos, Variação % 2014→2023
- Linha: nascidos vivos por ano
- Colunas: nascidos vivos por mês (sazonalidade) com legenda por ano ou filtro de ano
- Mapa (ou mapa de formas) / tabela: municípios com variação % de nascimentos entre o 1º e o último ano filtrado
- Filtros: ano, região intermediária, região imediata

### Dashboard 2 – Pré-natal (Pergunta 2: a cobertura de 7+ consultas melhorou em todas as regiões?)
- Cartão: % com 7+ consultas (ano filtrado) e diferença em pontos percentuais em relação a 2014
- Linha: % 7+ consultas por ano, uma linha por região intermediária
- Matriz: região imediata × ano com % 7+ consultas (formatação condicional em cores)
- Barras: faixa de consultas (Nenhuma, 1 a 3, 4 a 6, 7 ou mais)
- Filtros: ano, região, escolaridade da mãe, faixa de idade da mãe

### Dashboard 3 – Cesáreas (Pergunta 3: onde e para quais mães a cesárea é mais alta?)
- Cartão: % de cesáreas
- Barras: % cesárea por faixa de idade da mãe e por escolaridade
- Barras ordenadas: top 15 municípios com maior % de cesárea (com filtro de mínimo de nascimentos)
- Linha: % cesárea por ano
- Filtros: ano, região, raça/cor

### Dashboard 4 – Baixo peso e prematuridade (Pergunta 4: estão aumentando? para quais mães?)
- Cartões: % baixo peso e % prematuros
- Linha com as duas medidas por ano
- Barras: % baixo peso por faixa de idade da mãe (adolescentes e 40+ costumam ser maiores)
- Matriz: faixa de semanas × faixa de peso (contagem)
- Filtros: ano, região, escolaridade, faixa de consultas (para ver se quem fez menos pré-natal tem mais prematuro)

### Dashboard 5 – Mortalidade infantil (Pergunta 5: por que não caiu? onde se concentra? 1ª semana ou depois?)
- Cartões: Taxa de mortalidade infantil, Óbitos infantis, Taxa 2014 × ano selecionado
- Linha: TMI por ano, com destaque para 2020–2021 (`periodo_pandemia`)
- Colunas empilhadas 100%: óbitos por componente (neonatal precoce, tardio, pós-neonatal) por ano
- Tabela: municípios com TMI, óbitos e nascidos (usar `[TMI (mín. 500 nasc.)]` para não destacar município pequeno com 1 óbito)
- Mapa por região imediata
- Filtros: ano, região, sexo

## 5. Arquivos desta pasta
| Arquivo | Conteúdo |
|---|---|
| `README.md` | este planejamento |
| `medidas_dax.md` | todas as medidas DAX dos KPIs |
| `consultas_apoio.sql` | consultas SQL para conferir os números dos dashboards direto no banco |
| `nascimentos_es.pbix` | arquivo do Power BI (a fazer) |
| `prints/` | capturas de tela dos dashboards para a apresentação (a fazer) |
