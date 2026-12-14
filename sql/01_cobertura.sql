-- Cobertura: quantos dias de cada ano têm medição completa, por estação.
-- Serve para escolher a estação e decidir quais anos entram nas comparações.
-- Mês aproveitado: pelo menos 80% dos dias completos (regra explicada no README).
WITH meses AS (
    SELECT
        estacao, ano, mes,
        COUNT(*)          AS dias,
        COUNT(temp_max)   AS dias_temp,
        COUNT(umid_min)   AS dias_umid,
        COUNT(chuva)      AS dias_chuva
    FROM dias
    GROUP BY estacao, ano, mes
)
SELECT
    m.estacao,
    e.nome,
    m.ano,
    SUM(m.dias)                                              AS dias,
    ROUND(100.0 * SUM(m.dias_temp)  / SUM(m.dias), 1)        AS pct_dias_temp,
    ROUND(100.0 * SUM(m.dias_umid)  / SUM(m.dias), 1)        AS pct_dias_umid,
    ROUND(100.0 * SUM(m.dias_chuva) / SUM(m.dias), 1)        AS pct_dias_chuva,
    SUM(m.dias_temp  >= 0.8 * m.dias)                        AS meses_ok_temp,
    SUM(m.dias_umid  >= 0.8 * m.dias)                        AS meses_ok_umid,
    SUM(m.dias_chuva >= 0.8 * m.dias)                        AS meses_ok_chuva
FROM meses m
JOIN estacoes e ON e.estacao = m.estacao
GROUP BY m.estacao, m.ano
ORDER BY m.estacao, m.ano;
