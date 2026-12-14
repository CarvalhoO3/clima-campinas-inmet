-- Resumo por ano da estação principal (:estacao).
-- Mostra CTE (WITH) e funções de janela (AVG ... OVER).
--
-- O problema: a estação tem meses com falha. Um ano sem dezembro e janeiro parece "mais frio"
-- só porque faltaram os meses quentes. A saída é comparar cada mês com ele mesmo:
--   1. para cada mês aproveitado (80% dos dias completos), calcula a média das máximas;
--   2. tira a média do mesmo mês em todos os anos (função de janela por mês) = anomalia;
--   3. a anomalia do ano é a média das anomalias dos seus meses aproveitados.
-- Ano com pelo menos 8 meses aproveitados entra na tendência (ano_ok = 1).
WITH meses AS (
    SELECT ano, mes,
           COUNT(*)                   AS dias,
           COUNT(temp_max)            AS dias_temp,
           AVG(temp_max)              AS media_das_maximas,
           AVG(temp_media)            AS temp_media,
           AVG(temp_min)              AS media_das_minimas,
           SUM(temp_max >= 30)        AS dias_30,
           SUM(temp_max >= 34)        AS dias_34
    FROM dias
    WHERE estacao = :estacao
    GROUP BY ano, mes
),
anomalias AS (
    SELECT ano, mes, dias_30, dias_34,
           media_das_maximas
             - AVG(media_das_maximas) OVER (PARTITION BY mes) AS anom_maximas,
           temp_media
             - AVG(temp_media) OVER (PARTITION BY mes)        AS anom_media,
           media_das_minimas
             - AVG(media_das_minimas) OVER (PARTITION BY mes) AS anom_minimas
    FROM meses
    WHERE dias_temp >= 0.8 * dias
),
por_ano AS (
    SELECT ano,
           COUNT(*)                     AS meses_ok,
           ROUND(AVG(anom_maximas), 2)  AS anomalia_maximas,
           ROUND(AVG(anom_media), 2)    AS anomalia_media,
           ROUND(AVG(anom_minimas), 2)  AS anomalia_minimas,
           SUM(dias_30)                 AS dias_30_nos_meses_ok,
           SUM(dias_34)                 AS dias_34_nos_meses_ok
    FROM anomalias
    GROUP BY ano
),
extremos AS (
    SELECT ano, MAX(temp_max) AS maior_maxima, MIN(umid_min) AS menor_umidade
    FROM dias
    WHERE estacao = :estacao
    GROUP BY ano
)
SELECT
    p.ano, p.meses_ok, p.meses_ok >= 8 AS ano_ok,
    p.anomalia_maximas, p.anomalia_media, p.anomalia_minimas,
    p.dias_30_nos_meses_ok, p.dias_34_nos_meses_ok,
    e.maior_maxima, e.menor_umidade,
    -- cada ano contra a média dos anos aproveitados que vieram antes
    ROUND(p.anomalia_maximas - AVG(CASE WHEN p.meses_ok >= 8 THEN p.anomalia_maximas END) OVER (
        ORDER BY p.ano ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 2) AS acima_dos_anos_anteriores
FROM por_ano p
JOIN extremos e ON e.ano = p.ano
ORDER BY p.ano;
