-- Calendário mês x ano da estação principal: a base do "calendário de calor" do painel.
-- Cada linha é um mês de um ano. Mês com menos de 80% dos dias completos fica com mes_ok = 0
-- e aparece vazio no painel. Nos meses aproveitados, dias de calor, de ar seco e a chuva são
-- proporcionais aos dias medidos (ver o comentário em "meses").
--
-- anomalia_maximas: quanto a média das máximas do mês ficou acima (+) ou abaixo (-)
-- da média do mesmo mês em todos os anos aproveitados (função de janela por mês).
WITH meses AS (
    SELECT
        ano, mes,
        COUNT(*)                         AS dias,
        COUNT(temp_max)                  AS dias_temp,
        COUNT(umid_min)                  AS dias_umid,
        COUNT(chuva)                     AS dias_chuva,
        ROUND(AVG(temp_media), 2)        AS temp_media,
        ROUND(AVG(temp_max), 2)          AS media_das_maximas,
        MAX(temp_max)                    AS maior_maxima,
        -- contagens e chuva levadas ao mês inteiro: (valor nos dias medidos / dias medidos) x dias do mês,
        -- para um mês com dias faltando não contar menos calor ou menos chuva só por falta de medição
        ROUND(SUM(temp_max >= 30) * 1.0 * COUNT(*) / COUNT(temp_max), 1) AS dias_30,
        ROUND(SUM(temp_max >= 34) * 1.0 * COUNT(*) / COUNT(temp_max), 1) AS dias_34,
        ROUND(SUM(umid_min < 30)  * 1.0 * COUNT(*) / COUNT(umid_min), 1) AS dias_umid_30,
        ROUND(SUM(chuva)          * 1.0 * COUNT(*) / COUNT(chuva), 1)    AS chuva_mm
    FROM dias
    WHERE estacao = :estacao
    GROUP BY ano, mes
),
marcados AS (
    SELECT *,
           dias_temp  >= 0.8 * dias AS mes_ok,
           dias_umid  >= 0.8 * dias AS mes_ok_umid,
           dias_chuva >= 0.8 * dias AS mes_ok_chuva
    FROM meses
)
SELECT
    ano, mes, dias, dias_temp, dias_umid, dias_chuva, mes_ok, mes_ok_umid, mes_ok_chuva,
    CASE WHEN mes_ok THEN temp_media END        AS temp_media,
    CASE WHEN mes_ok THEN media_das_maximas END AS media_das_maximas,
    CASE WHEN mes_ok THEN maior_maxima END      AS maior_maxima,
    CASE WHEN mes_ok THEN dias_30 END           AS dias_30,
    CASE WHEN mes_ok THEN dias_34 END           AS dias_34,
    CASE WHEN mes_ok_umid THEN dias_umid_30 END AS dias_umid_30,
    CASE WHEN mes_ok_chuva THEN chuva_mm END    AS chuva_mm,
    CASE WHEN mes_ok THEN ROUND(media_das_maximas - AVG(CASE WHEN mes_ok THEN media_das_maximas END)
         OVER (PARTITION BY mes), 2) END        AS anomalia_maximas
FROM marcados
ORDER BY ano, mes;
