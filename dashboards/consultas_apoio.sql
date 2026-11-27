-- Consultas para conferir os numeros dos dashboards direto no PostgreSQL
-- (rodar conectado no banco dw_nascimentos_es)
SET search_path TO dw;

-- P1: municipios com maior queda de nascimentos (2014 x 2023)
SELECT municipio,
       SUM(CASE WHEN ano = 2014 THEN nascidos_vivos END) AS nasc_2014,
       SUM(CASE WHEN ano = 2023 THEN nascidos_vivos END) AS nasc_2023,
       ROUND(100.0 * (SUM(CASE WHEN ano = 2023 THEN nascidos_vivos END)
                    - SUM(CASE WHEN ano = 2014 THEN nascidos_vivos END))
             / SUM(CASE WHEN ano = 2014 THEN nascidos_vivos END), 1) AS var_pct
FROM vw_kpi_municipio_ano
GROUP BY municipio
HAVING SUM(CASE WHEN ano = 2014 THEN nascidos_vivos END) >= 500
ORDER BY var_pct
LIMIT 10;

-- P1: sazonalidade (nascimentos por mes, media dos 10 anos)
SELECT t.mes, t.nome_mes, ROUND(SUM(f.qtd_nascimento) / 10.0) AS media_nascimentos
FROM fato_nascimento f JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
GROUP BY t.mes, t.nome_mes ORDER BY t.mes;

-- P2: % 7+ consultas por regiao intermediaria e ano
SELECT m.regiao_intermediaria, t.ano,
       ROUND(100.0 * SUM(f.sete_mais_consultas)
             / SUM(CASE WHEN p.faixa_consultas <> 'Ignorado' THEN 1 END), 1) AS pct_7_consultas
FROM fato_nascimento f
JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
JOIN dim_municipio m ON m.sk_municipio = f.sk_municipio
JOIN dim_parto p ON p.sk_parto = f.sk_parto
WHERE m.sk_municipio > 0
GROUP BY 1, 2 ORDER BY 1, 2;

-- P3: % cesarea por escolaridade da mae
SELECT ma.escolaridade,
       ROUND(100.0 * SUM(f.cesarea) / SUM(CASE WHEN p.tipo_parto <> 'Ignorado' THEN 1 END), 1) AS pct_cesarea,
       COUNT(*) AS nascimentos
FROM fato_nascimento f
JOIN dim_mae ma ON ma.sk_mae = f.sk_mae
JOIN dim_parto p ON p.sk_parto = f.sk_parto
GROUP BY 1 ORDER BY 2 DESC;

-- P4: % baixo peso e prematuro por faixa de idade da mae
SELECT ma.faixa_idade,
       ROUND(100.0 * SUM(f.baixo_peso) / COUNT(*), 1) AS pct_baixo_peso,
       ROUND(100.0 * SUM(f.prematuro) / COUNT(*), 1)  AS pct_prematuro,
       COUNT(*) AS nascimentos
FROM fato_nascimento f JOIN dim_mae ma ON ma.sk_mae = f.sk_mae
GROUP BY 1 ORDER BY 1;

-- P5: obitos infantis por componente e ano
SELECT t.ano, i.componente, SUM(f.qtd_obito) AS obitos
FROM fato_obito_infantil f
JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
JOIN dim_idade_obito i ON i.sk_idade_obito = f.sk_idade_obito
GROUP BY 1, 2 ORDER BY 1, 2;

-- P5: municipios com maior TMI no periodo todo (minimo 2000 nascimentos em 10 anos)
SELECT municipio, SUM(nascidos_vivos) AS nascidos, SUM(obitos_infantis) AS obitos,
       ROUND(1000.0 * SUM(obitos_infantis) / SUM(nascidos_vivos), 1) AS tmi
FROM vw_kpi_municipio_ano
GROUP BY municipio
HAVING SUM(nascidos_vivos) >= 2000
ORDER BY tmi DESC
LIMIT 10;
