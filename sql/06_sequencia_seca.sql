-- Maior sequência de dias seguidos sem chuva (menos de 1 mm no dia) em cada ano.
-- Técnica de "ilhas": a diferença entre o número do dia e a posição dentro dos dias secos
-- é constante enquanto os dias secos são seguidos.
-- Um dia sem as 24 horas de chuva medidas quebra a sequência (não dá para saber se choveu),
-- então o número pode ficar abaixo do real em anos com falhas.
WITH numerados AS (
    SELECT
        data, ano, chuva,
        CAST(julianday(data) AS INTEGER) AS dia_n
    FROM dias
    WHERE estacao = :estacao
),
secos AS (
    SELECT
        data, ano, dia_n,
        dia_n - ROW_NUMBER() OVER (ORDER BY dia_n) AS ilha
    FROM numerados
    WHERE chuva IS NOT NULL AND chuva < 1
),
ilhas AS (
    SELECT ilha, MIN(data) AS inicio, MAX(data) AS fim, COUNT(*) AS dias_seguidos
    FROM secos
    GROUP BY ilha
),
por_ano AS (
    -- a sequência conta para o ano em que terminou
    SELECT
        CAST(substr(fim, 1, 4) AS INTEGER) AS ano, inicio, fim, dias_seguidos,
        ROW_NUMBER() OVER (PARTITION BY substr(fim, 1, 4) ORDER BY dias_seguidos DESC, inicio) AS ordem
    FROM ilhas
)
SELECT ano, inicio, fim, dias_seguidos
FROM por_ano
WHERE ordem = 1
ORDER BY ano;
