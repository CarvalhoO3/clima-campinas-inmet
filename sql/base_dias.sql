-- Base diária: transforma as medições de hora em hora em uma linha por dia.
-- Roda antes das outras consultas (o analise.py cria a tabela "dias" com ela).
--
-- O INMET grava a hora em UTC. O analise.py já converteu para a hora de Brasília
-- (UTC-3), então "data" aqui é o dia local, de 0h a 23h.
--
-- Regra de dia completo (explicada no README):
--   temperatura e umidade: pelo menos 20 das 24 horas com medição;
--   chuva: as 24 horas com medição (uma hora sem dado pode esconder uma pancada de chuva).
-- Dia incompleto fica na tabela, mas com o valor vazio (NULL) e não entra nas contas.

DROP TABLE IF EXISTS dias;

CREATE TABLE dias AS
WITH por_dia AS (
    SELECT
        estacao,
        data,
        CAST(substr(data, 1, 4) AS INTEGER)  AS ano,
        CAST(substr(data, 6, 2) AS INTEGER)  AS mes,
        COUNT(temp)                          AS horas_temp,
        COUNT(umid)                          AS horas_umid,
        COUNT(chuva)                         AS horas_chuva,
        AVG(temp)                            AS temp_media,
        -- a máxima da hora anterior pega o pico entre duas leituras; sem ela, vale a leitura da hora
        MAX(COALESCE(temp_max_h, temp))      AS temp_max,
        MIN(COALESCE(temp_min_h, temp))      AS temp_min,
        MIN(COALESCE(umid_min_h, umid))      AS umid_min,
        SUM(chuva)                           AS chuva
    FROM horas
    GROUP BY estacao, data
)
SELECT
    estacao, data, ano, mes, horas_temp, horas_umid, horas_chuva,
    CASE WHEN horas_temp  >= 20 THEN ROUND(temp_media, 2) END AS temp_media,
    CASE WHEN horas_temp  >= 20 THEN temp_max END             AS temp_max,
    CASE WHEN horas_temp  >= 20 THEN temp_min END             AS temp_min,
    CASE WHEN horas_umid  >= 20 THEN umid_min END             AS umid_min,
    CASE WHEN horas_chuva  = 24 THEN ROUND(chuva, 1) END      AS chuva
FROM por_dia;

CREATE INDEX idx_dias ON dias (estacao, ano, mes);
