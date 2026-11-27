# Nascimentos e Mortalidade Infantil no Espírito Santo (2014–2023)

Trabalho prático da disciplina **COM11075 – Tópicos Especiais em BD II** (UFES/CCENS – Departamento de Computação)
Prof. Antonio Almeida de Barros Junior

**Dupla:** Hiago do Carmo Lopes (2022200636) · Gustavo Wesley de Souza (2023200945)

---

## 1. O projeto

Solução de Business Intelligence com dados públicos do SUS e do IBGE para responder:

> **O cuidado com a gestante e o bebê está melhorando no ES? Em quais municípios os resultados são piores?**

A taxa de mortalidade infantil do ES era 11,3 por mil nascidos vivos em 2014 e 11,6 em 2023, ou seja, não caiu em 10 anos. O objetivo é cruzar nascimentos e óbitos por município e ao longo do tempo para ajudar a Secretaria de Saúde a decidir onde investir (pré-natal, maternidades, UTI neonatal).

### Entregas
| Entrega | Conteúdo | Situação |
|---|---|---|
| 1 | Tema, bases, KPIs, dimensões, modelo multidimensional, arquitetura inicial | feita (`apresentacoes/`) |
| 2 | Data Warehouse + processo de ETL em Python | **feita** (`etl/`, `dw/`, `docs/`) |
| 3 | Dashboards no Power BI | planejada (`dashboards/`) |

## 2. Bases de dados

| Base | Fonte | Período | Registros (ES) | Formato |
|---|---|---|---|---|
| SINASC – Nascidos vivos | Ministério da Saúde / OpenDataSUS | 2014–2023 | 544.551 nascimentos | CSV (`;`) dentro de `.zip` |
| SIM – Mortalidade | Ministério da Saúde / OpenDataSUS | 2014–2023 | 5.972 óbitos de menores de 1 ano | CSV (`;`) dentro de `.zip` |
| Municípios | IBGE – API de Localidades | divisão atual | 78 municípios | JSON |

Os arquivos do OpenDataSUS são **nacionais** (~2,5 a 3 milhões de linhas por ano no SINASC); o ETL baixa tudo e guarda só o recorte do ES.
Integração: SINASC e SIM se ligam por **município + ano/mês**; o IBGE completa o município com região imediata e intermediária.

## 3. KPIs e perguntas analíticas

| KPI | Cálculo |
|---|---|
| Nascidos vivos | contagem |
| % de cesáreas | cesáreas ÷ nascimentos com tipo de parto informado × 100 |
| % com 7 ou mais consultas de pré-natal | nasc. com 7+ consultas ÷ nasc. com consultas informadas × 100 |
| % de mães adolescentes (10 a 19 anos) | nasc. de mães 10–19 ÷ nascimentos × 100 |
| % de baixo peso (< 2.500 g) | bebês < 2.500 g ÷ nasc. com peso informado × 100 |
| % de prematuros (< 37 semanas) | prematuros ÷ nasc. com duração informada × 100 |
| Taxa de mortalidade infantil | óbitos de menores de 1 ano ÷ nascidos vivos × 1.000 |

1. Os nascimentos estão caindo no ES? Em quais municípios a queda é maior?
2. A cobertura do pré-natal (7+ consultas) melhorou em todas as regiões do estado?
3. Em quais municípios e para quais mães (idade, escolaridade) a taxa de cesárea é mais alta?
4. O baixo peso e a prematuridade estão aumentando? Para quais grupos de mães?
5. Por que a mortalidade infantil não caiu? Em quais municípios os óbitos se concentram, e eles acontecem mais na primeira semana de vida ou depois?

## 4. Arquitetura

```
 Fontes                 Extração            Transformação          Data Warehouse         BI
┌──────────────┐      ┌──────────────┐     ┌────────────────┐     ┌────────────────┐    ┌──────────┐
│ OpenDataSUS  │      │ extrair.py   │     │ transformar.py │     │ PostgreSQL 16  │    │ Power BI │
│ SINASC, SIM  │ ───> │ download zip │ ──> │ pandas: limpa, │ ──> │ schema dw      │ ─> │ 5 dash-  │
│ (CSV/zip)    │      │ filtro ES em │     │ padroniza,     │     │ 2 fatos +      │    │ boards   │
│ IBGE (JSON)  │      │ chunks       │     │ monta dims     │     │ 7 dimensões    │    │          │
└──────────────┘      └──────────────┘     └────────────────┘     └────────────────┘    └──────────┘
                        dados/brutos         dados/processados      carregar.py + validar.py
                        dados/staging
```

### Modelo multidimensional (duas estrelas com dimensões compartilhadas)

- **fato_nascimento** – grão: 1 nascido vivo de mãe residente no ES. Medidas: `qtd_nascimento`, `cesarea`, `sete_mais_consultas`, `mae_adolescente`, `baixo_peso`, `prematuro` (0/1).
- **fato_obito_infantil** – grão: 1 óbito de menor de 1 ano residente no ES. Medida: `qtd_obito`.
- Dimensões compartilhadas: `dim_tempo` (Ano › Mês), `dim_municipio` (UF › Região intermediária › Região imediata › Município), `dim_sexo`.
- Só do nascimento: `dim_mae`, `dim_parto`, `dim_bebe`. Só do óbito: `dim_idade_obito` (Componente › Faixa).

Detalhes das colunas em [`docs/dicionario_dw.md`](docs/dicionario_dw.md). As taxas não ficam guardadas: são calculadas no Power BI somando as medidas (ex.: `TMI = Σ qtd_obito ÷ Σ qtd_nascimento × 1000`).

## 5. Tecnologias

| Camada | Ferramenta |
|---|---|
| Linguagem do ETL | Python 3.12 |
| Bibliotecas | pandas, requests, SQLAlchemy, psycopg2, python-dotenv |
| Data Warehouse | PostgreSQL 16 |
| BI / Dashboards | Power BI Desktop |
| Versionamento | Git / GitHub |

## 6. Estrutura das pastas

```
trabalho2BI/
├── README.md                  este arquivo
├── requirements.txt           bibliotecas Python
├── .env.example               modelo de configuração do banco (copiar para .env)
├── dados/
│   ├── brutos/                zips do OpenDataSUS e JSON do IBGE (baixados pelo ETL, fora do git)
│   ├── staging/               recorte do ES ainda sem tratamento (gerado, fora do git)
│   └── processados/           dimensões e fatos em CSV, prontos para a carga
├── etl/
│   ├── config.py              caminhos, anos, URLs e conexão
│   ├── extrair.py             E - download e filtro do ES
│   ├── transformar.py         T - limpeza, padronização, faixas, flags, dimensões
│   ├── carregar.py            L - cria o DW e carrega com COPY
│   ├── validar.py             conferência da carga e comparação com o TabNet
│   ├── exemplos.py            gera os exemplos antes/depois
│   ├── main.py                roda tudo em sequência
│   ├── log.py                 log em tela e em arquivo
│   └── logs/                  um .log por execução (fora do git)
├── dw/
│   └── sql/
│       ├── 01_ddl.sql         criação do schema, dimensões e fatos
│       └── 02_views.sql       views de KPIs para conferência
├── docs/
│   ├── Trabalho 01-Arquitetura de BI.pdf   enunciado
│   ├── transformacoes.md      registro das transformações e dificuldades (Entrega 2)
│   ├── exemplos_antes_depois.md
│   ├── validacao_carga.md     resultado da validação (gerado pelo ETL)
│   └── dicionario_dw.md       tabelas e colunas do DW
├── dashboards/
│   ├── README.md              planejamento dos 5 dashboards e conexão do Power BI
│   ├── medidas_dax.md         medidas DAX dos KPIs
│   └── consultas_apoio.sql    SQL para conferir os números dos dashboards
├── apresentacoes/             slides de cada entrega
└── referencias/
    └── referencias.md         links das fontes e dicionários de dados
```

## 7. Como executar

Pré-requisitos: Python 3.10+ e PostgreSQL rodando (testado com 16). Espaço em disco: ~2,5 GB (os zips nacionais).

```powershell
# 1. ambiente
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

# 2. configurar o banco (editar usuário/senha se precisar)
copy .env.example .env

# 3. rodar o ETL completo (~10 min na primeira vez por causa do download de ~1,9 GB)
python etl/main.py

# rodar de novo sem baixar/extrair (usa dados/staging), ~1,5 min
python etl/main.py --sem-download

# gerar os exemplos antes/depois (opcional)
python etl/exemplos.py
```

O processo é **reexecutável**: os downloads que já existem são pulados e a carga recria o schema `dw` do zero a cada execução. Cada execução gera um log em `etl/logs/` e atualiza `docs/validacao_carga.md`.

Para os dashboards, ver [`dashboards/README.md`](dashboards/README.md).

## 8. Resultado da carga (resumo)

| Ano | Nascidos vivos | Óbitos < 1 ano | TMI | % cesárea | % 7+ consultas | % mães adolesc. | % baixo peso | % prematuros |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2014 | 56.548 | 639 | 11,3 | 66,8 | 67,0 | 17,7 | 7,8 | 9,7 |
| 2019 | 54.925 | 585 | 10,7 | 60,0 | 72,2 | 13,2 | 8,0 | 9,5 |
| 2020 | 53.767 | 525 | 9,8 | 60,2 | 70,9 | 12,7 | 8,0 | 9,5 |
| 2023 | 52.187 | 605 | 11,6 | 61,1 | 75,7 | 10,6 | 9,3 | 10,7 |

Os valores de 2014 e 2023 batem com os do TabNet/DATASUS apresentados na Entrega 1. Tabela completa em [`docs/validacao_carga.md`](docs/validacao_carga.md).
