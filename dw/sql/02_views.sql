-- Views de apoio para validacao e para o Power BI.
-- As taxas NAO ficam guardadas nas fatos; aqui sao calculadas so para conferencia.
SET search_path TO dw;

-- KPIs por municipio e ano (junta as duas estrelas pelas dimensoes compartilhadas)
CREATE OR REPLACE VIEW vw_kpi_municipio_ano AS
WITH n AS (
    SELECT t.ano, f.sk_municipio,
           SUM(f.qtd_nascimento)        AS nascidos_vivos,
           SUM(f.cesarea)               AS cesareas,
           SUM(CASE WHEN p.tipo_parto <> 'Ignorado' THEN 1 ELSE 0 END) AS com_parto_informado,
           SUM(f.sete_mais_consultas)   AS sete_mais_consultas,
           SUM(CASE WHEN p.faixa_consultas <> 'Ignorado' THEN 1 ELSE 0 END) AS com_consultas_informadas,
           SUM(f.mae_adolescente)       AS maes_adolescentes,
           SUM(f.baixo_peso)            AS baixo_peso,
           SUM(CASE WHEN b.faixa_peso <> 'Ignorado' THEN 1 ELSE 0 END) AS com_peso_informado,
           SUM(f.prematuro)             AS prematuros,
           SUM(CASE WHEN b.faixa_semanas <> 'Ignorado' THEN 1 ELSE 0 END) AS com_semanas_informadas
    FROM fato_nascimento f
    JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
    JOIN dim_parto p ON p.sk_parto = f.sk_parto
    JOIN dim_bebe  b ON b.sk_bebe  = f.sk_bebe
    GROUP BY t.ano, f.sk_municipio
), o AS (
    SELECT t.ano, f.sk_municipio, SUM(f.qtd_obito) AS obitos_infantis
    FROM fato_obito_infantil f
    JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
    GROUP BY t.ano, f.sk_municipio
)
SELECT n.ano, m.nome AS municipio, m.regiao_imediata, m.regiao_intermediaria,
       n.nascidos_vivos, COALESCE(o.obitos_infantis, 0) AS obitos_infantis,
       ROUND(100.0 * n.cesareas / NULLIF(n.com_parto_informado, 0), 1)                AS pct_cesarea,
       ROUND(100.0 * n.sete_mais_consultas / NULLIF(n.com_consultas_informadas, 0), 1) AS pct_7_consultas,
       ROUND(100.0 * n.maes_adolescentes / NULLIF(n.nascidos_vivos, 0), 1)            AS pct_mae_adolescente,
       ROUND(100.0 * n.baixo_peso / NULLIF(n.com_peso_informado, 0), 1)               AS pct_baixo_peso,
       ROUND(100.0 * n.prematuros / NULLIF(n.com_semanas_informadas, 0), 1)           AS pct_prematuro,
       ROUND(1000.0 * COALESCE(o.obitos_infantis, 0) / NULLIF(n.nascidos_vivos, 0), 1) AS taxa_mort_infantil
FROM n
JOIN dim_municipio m ON m.sk_municipio = n.sk_municipio
LEFT JOIN o ON o.ano = n.ano AND o.sk_municipio = n.sk_municipio;

-- KPIs do estado por ano (e o que comparamos com o TabNet na validacao)
CREATE OR REPLACE VIEW vw_kpi_es_ano AS
WITH n AS (
    SELECT t.ano,
           SUM(f.qtd_nascimento) AS nascidos_vivos,
           ROUND(100.0 * SUM(f.cesarea) / SUM(CASE WHEN p.tipo_parto <> 'Ignorado' THEN 1 END), 1) AS pct_cesarea,
           ROUND(100.0 * SUM(f.sete_mais_consultas) / SUM(CASE WHEN p.faixa_consultas <> 'Ignorado' THEN 1 END), 1) AS pct_7_consultas,
           ROUND(100.0 * SUM(f.mae_adolescente) / SUM(f.qtd_nascimento), 1) AS pct_mae_adolescente,
           ROUND(100.0 * SUM(f.baixo_peso) / SUM(CASE WHEN b.faixa_peso <> 'Ignorado' THEN 1 END), 1) AS pct_baixo_peso,
           ROUND(100.0 * SUM(f.prematuro) / SUM(CASE WHEN b.faixa_semanas <> 'Ignorado' THEN 1 END), 1) AS pct_prematuro
    FROM fato_nascimento f
    JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
    JOIN dim_parto p ON p.sk_parto = f.sk_parto
    JOIN dim_bebe  b ON b.sk_bebe  = f.sk_bebe
    GROUP BY t.ano
), o AS (
    SELECT t.ano, SUM(f.qtd_obito) AS obitos_infantis
    FROM fato_obito_infantil f JOIN dim_tempo t ON t.sk_tempo = f.sk_tempo
    GROUP BY t.ano
)
SELECT n.*, o.obitos_infantis,
       ROUND(1000.0 * o.obitos_infantis / n.nascidos_vivos, 1) AS taxa_mort_infantil
FROM n JOIN o ON o.ano = n.ano
ORDER BY n.ano;
