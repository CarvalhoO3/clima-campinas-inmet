-- Como é cada mês do ano, em média, e como mudou entre a primeira e a segunda metade da série.
-- Usa só meses aproveitados (80% dos dias completos). Os números são médias por mês:
-- "dias_30" = quantos dias com máxima de 30 °C ou mais um mês daquele tipo costuma ter.
-- Um mês aproveitado pode ter até 20% dos dias sem medição: as contagens e a chuva de cada mês
-- são proporcionais aos dias medidos e levadas ao mês inteiro, para os dois períodos ficarem comparáveis.
-- Períodos: 2008 a 2016 (antes) e 2017 a 2025 (depois), 9 anos cada.
WITH meses AS (
    SELECT
        ano, mes,
        CASE WHEN ano <= 2016 THEN 'antes' ELSE 'depois' END AS periodo,
        COUNT(*)                     AS dias,
        COUNT(temp_max)              AS dias_temp,
        COUNT(umid_min)              AS dias_umid,
        COUNT(chuva)                 AS dias_chuva,
        AVG(temp_max)                AS media_das_maximas,
        AVG(temp_media)              AS temp_media,
        -- contagens e chuva levadas ao mês inteiro: (valor nos dias medidos / dias medidos) x dias do mês
        SUM(temp_max >= 30) * 1.0 * COUNT(*) / COUNT(temp_max) AS dias_30,
        SUM(temp_max >= 34) * 1.0 * COUNT(*) / COUNT(temp_max) AS dias_34,
        SUM(umid_min < 30)  * 1.0 * COUNT(*) / COUNT(umid_min) AS dias_umid_30,
        SUM(chuva)          * 1.0 * COUNT(*) / COUNT(chuva)    AS chuva_mm
    FROM dias
    WHERE estacao = :estacao
    GROUP BY ano, mes
),
ok AS (
    SELECT *,
           dias_temp  >= 0.8 * dias AS mes_ok,
           dias_umid  >= 0.8 * dias AS mes_ok_umid,
           dias_chuva >= 0.8 * dias AS mes_ok_chuva
    FROM meses
)
SELECT
    mes,
    SUM(mes_ok)                                                              AS anos_ok_temp,
    ROUND(AVG(CASE WHEN mes_ok THEN temp_media END), 1)                      AS temp_media,
    ROUND(AVG(CASE WHEN mes_ok THEN media_das_maximas END), 1)               AS media_das_maximas,
    ROUND(AVG(CASE WHEN mes_ok THEN dias_30 END), 1)                         AS dias_30,
    ROUND(AVG(CASE WHEN mes_ok THEN dias_34 END), 1)                         AS dias_34,
    ROUND(AVG(CASE WHEN mes_ok_umid THEN dias_umid_30 END), 1)               AS dias_umid_30,
    SUM(mes_ok_chuva)                                                        AS anos_ok_chuva,
    ROUND(AVG(CASE WHEN mes_ok_chuva THEN chuva_mm END), 0)                  AS chuva_mm,
    ROUND(AVG(CASE WHEN mes_ok AND periodo = 'antes'  THEN dias_30 END), 1)  AS dias_30_antes,
    ROUND(AVG(CASE WHEN mes_ok AND periodo = 'depois' THEN dias_30 END), 1)  AS dias_30_depois,
    ROUND(AVG(CASE WHEN mes_ok AND periodo = 'antes'  THEN dias_34 END), 1)  AS dias_34_antes,
    ROUND(AVG(CASE WHEN mes_ok AND periodo = 'depois' THEN dias_34 END), 1)  AS dias_34_depois,
    ROUND(AVG(CASE WHEN mes_ok_umid AND periodo = 'antes'  THEN dias_umid_30 END), 1) AS dias_umid_30_antes,
    ROUND(AVG(CASE WHEN mes_ok_umid AND periodo = 'depois' THEN dias_umid_30 END), 1) AS dias_umid_30_depois,
    ROUND(AVG(CASE WHEN mes_ok_chuva AND periodo = 'antes'  THEN chuva_mm END), 0)    AS chuva_mm_antes,
    ROUND(AVG(CASE WHEN mes_ok_chuva AND periodo = 'depois' THEN chuva_mm END), 0)    AS chuva_mm_depois
FROM ok
GROUP BY mes
ORDER BY mes;
