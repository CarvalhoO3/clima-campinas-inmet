-- Conferência com a segunda estação: as duas mostram a mesma direção?
-- Mesmo método do 02_anual.sql (anomalia de cada mês contra o mesmo mês dos outros anos),
-- feito para as duas estações de uma vez com PARTITION BY estacao, mes.
WITH meses AS (
    SELECT estacao, ano, mes,
           COUNT(*)        AS dias,
           COUNT(temp_max) AS dias_temp,
           AVG(temp_max)   AS media_das_maximas
    FROM dias
    GROUP BY estacao, ano, mes
),
anomalias AS (
    SELECT estacao, ano, mes,
           media_das_maximas - AVG(media_das_maximas) OVER (PARTITION BY estacao, mes) AS anom
    FROM meses
    WHERE dias_temp >= 0.8 * dias
)
SELECT a.estacao, e.nome, e.distancia_campinas_km, a.ano,
       COUNT(*)              AS meses_ok,
       ROUND(AVG(a.anom), 2) AS anomalia_maximas
FROM anomalias a
JOIN estacoes e ON e.estacao = a.estacao
GROUP BY a.estacao, a.ano
HAVING COUNT(*) >= 8
ORDER BY a.estacao, a.ano;
