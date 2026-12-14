-- Os 15 dias mais quentes da série na estação principal (máxima do dia),
-- com a posição no ranking geral e a posição dentro do próprio ano (ROW_NUMBER).
WITH ranking AS (
    SELECT
        data, ano, mes, temp_max, umid_min,
        ROW_NUMBER() OVER (ORDER BY temp_max DESC, data)                  AS posicao,
        ROW_NUMBER() OVER (PARTITION BY ano ORDER BY temp_max DESC, data) AS posicao_no_ano
    FROM dias
    WHERE estacao = :estacao AND temp_max IS NOT NULL
)
SELECT posicao, data, ano, mes, temp_max, umid_min, posicao_no_ano
FROM ranking
WHERE posicao <= 15
ORDER BY posicao;
