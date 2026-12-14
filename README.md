# Relatório de campo: a estação A739 do INMET como referência do clima de Campinas, 2008 a 2025

Português | [English](README.en.md)

## Resumo

1. Na estação A739 (Itapira, a 60 km de Campinas), a média das temperaturas máximas subiu **1,10 °C por década** de 2008 a 2025, com intervalo de 95% de 0,62 a 1,57 °C.
2. O ano típico passou de 25 para 33 dias com máxima de 34 °C ou mais (2008 a 2016 contra 2017 a 2025) e de 100 para 112 dias com umidade abaixo de 30%. A chuva do ano ficou parecida.
3. Setembro e outubro juntam calor forte e ar seco no mesmo mês, antes das chuvas. É a janela que energia, lavoura e entregas precisam planejar.

Os gráficos, o calendário mês a mês e a seção "Planejar" estão no [painel](https://carvalhoo3.github.io/clima-campinas-inmet/painel.html).

![Calendário de calor: cada mês contra o normal daquele mês, 2008 a 2025](graficos/calendario_calor.png)

## Estação e instrumento

Campinas não tem estação automática do INMET. Usei a A739 (Itapira), a 60 km do centro de Campinas e a 635 m de altitude, a mais próxima com série longa. A A726 (Piracicaba, 62 km) serve de conferência. A A701 (São Paulo, Mirante) tem série completa, mas fica mais longe e no meio da cidade grande; a A744 (Bragança Paulista) tem série curta.

As estações automáticas medem de hora em hora. Entraram data, hora, chuva, temperatura, máxima e mínima da hora, umidade e umidade mínima da hora. A hora vem em UTC e foi convertida para a de Brasília (UTC-3).

## Origem dos dados

[Dados históricos do INMET](https://portal.inmet.gov.br/dadoshistoricos) (Instituto Nacional de Meteorologia): um arquivo zip por ano, com um CSV por estação automática e uma linha por hora. Período: 2008 a 2025, 18 arquivos anuais (1,7 GB ao todo). Os zips e o banco SQLite montado a partir deles ficam em `dados/`, fora do git; o repositório guarda só os resultados agregados.

Licença: a [página do INMET sobre os dados](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet) diz que "os dados coletados pelo Inmet são públicos e podem ser acessados gratuitamente", sem nomear uma licença. Vale então o [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), da política de dados abertos do governo federal (art. 2º, III, e art. 3º, IV): uso livre, citando a fonte. A mesma página avisa que os dados das estações automáticas são brutos, sem validação, e que o uso é de responsabilidade de quem usa.

## Controle de qualidade das medições

Estação automática fica dias ou meses sem medir. Se a conta ignorar isso, um ano sem dezembro e janeiro parece mais frio só porque faltaram os meses quentes. Critérios aplicados:

| Item | Critério |
|---|---|
| Dia completo | 20 horas ou mais com temperatura e umidade medidas; para a chuva do dia, as 24 horas |
| Mês aproveitado | 80% ou mais dos dias completos: 174 de 216 meses (81%) |
| Comparação | a média das máximas de cada mês contra a média do mesmo mês em todos os anos (a anomalia); o valor do ano é a média das anomalias dos meses aproveitados |
| Ano na tendência | 8 meses aproveitados ou mais; 2020, 2021 e 2022 ficaram de fora, com a estação parada boa parte do tempo |
| Antes e depois | 2008 a 2016 contra 2017 a 2025, mês a mês, cada mês com a média dos anos em que foi aproveitado; o ano típico soma os 12 meses |
| Leitura impossível | chuva acima de 150 mm numa hora, temperatura fora de -5 a 45 °C ou umidade fora de 1 a 100% viram vazio |

O script mostra, ano a ano, quantas horas vieram repetidas, vazias ou fora da faixa.

## Procedimento

1. O `analise.py` abre cada zip sem extrair, lê só as duas estações e grava as horas num banco SQLite.
2. Oito consultas comentadas em [`sql/`](sql/) transformam horas em dias, meses e anos: `base_dias.sql` (dia com média, máxima, mínima, umidade mínima e chuva, e a marca de dia completo), `01_cobertura.sql` (dias e meses aproveitados), `02_anual.sql` (anomalia de cada ano, dias quentes e extremos), `03_calendario.sql` (mês x ano), `04_mes_a_mes.sql` (médias por mês e a comparação dos dois períodos), `05_dias_mais_quentes.sql` (os 15 dias mais quentes, com posição geral e por ano), `06_sequencia_seca.sql` (maior sequência sem chuva por ano) e `07_estacoes.sql` (a mesma anomalia nas duas estações).
3. Uma regressão linear em Python mede a tendência por década, com intervalo de 95% e valor-p; a distribuição t de Student está escrita no próprio script, sem scipy.
4. Saem 9 tabelas em [`resultados/`](resultados/), 6 gráficos em [`graficos/`](graficos/), `numeros.json`, `conclusoes.md` e o `painel.html`.

## Medições

Bloco reescrito pelo `analise.py` a cada execução, igual a `resultados/conclusoes.md`:

<!-- CONCLUSOES:INICIO -->
1. Temperatura máxima: na estação A739 (Itapira, a 60 km de Campinas), a média das temperaturas máximas subiu +1,10 °C por década de 2008 a 2025 (regressão linear com 15 anos; intervalo de 95%: 0,62 a 1,57 °C; valor-p menor que 0,001). Os 3 anos mais quentes da série foram 2024, 2025 e 2019.
2. A estação de Piracicaba (62 km) mostra a mesma direção: +0,81 °C por década nas máximas (95%: 0,24 a 1,39). A temperatura média subiu menos (+0,20 °C por década, 95%: -0,15 a 0,55) e a média das mínimas não subiu (-0,36 °C por década, 95%: -0,76 a 0,04): o aumento aparece nas horas mais quentes do dia.
3. Um ano típico de 2017 a 2025 teve 189 dias com máxima de 30 °C ou mais, contra 157 em 2008 a 2016, e 33 dias de 34 °C ou mais, contra 25. Os meses que mais ganharam dias de 30 °C foram março, setembro e maio (+8,1, +6,7 e +5,0 dias por mês).
4. O calor extremo pesa no fim do inverno e na primavera: outubro e setembro têm mais dias de 34 °C ou mais (6,3 e 5,0 por mês, em média), e todos os 15 dias mais quentes da série caíram entre setembro e novembro. O recorde foi 39,6 °C em 26/09/2023, com umidade mínima de 18%.
5. Umidade e chuva: os dias com umidade abaixo de 30% (nível de atenção) passaram de 100 para 112 num ano típico, concentrados em agosto, setembro e julho (20,5, 18,4 e 16,5 dias por mês). A chuva de um ano típico ficou parecida (1.374 mm antes, 1.429 mm depois); janeiro, fevereiro, março, novembro e dezembro juntam 70% dela. A maior sequência sem chuva foi de 63 dias, de 14/06 a 15/08 de 2017.
6. Calendário de risco para planejar: calor forte em janeiro, fevereiro, setembro, outubro e dezembro; ar seco em julho, agosto, setembro e outubro; chuva forte em janeiro, fevereiro, março, novembro e dezembro. Setembro e outubro somam calor forte e ar seco no mesmo mês.
<!-- CONCLUSOES:FIM -->

## Tendência das máximas

Cada ano aproveitado vira um número: quanto a média das máximas ficou acima ou abaixo do normal. A regressão traça a reta que melhor passa por esses 15 pontos, e a inclinação vezes 10 é a subida por década. O intervalo de 95% é a faixa onde a inclinação verdadeira deve estar, dado o quanto os anos se espalham em volta da reta. A faixa inteira, de 0,62 a 1,57 °C, fica acima de zero, então as máximas subiram nesse período. O valor-p, menor que 0,001, aponta o mesmo: uma subida desse tamanho seria muito improvável se a temperatura estivesse parada e só variasse ao acaso. A reta explica 66% da variação entre os anos (R² de 0,66). Na temperatura média o intervalo vai de -0,15 a 0,55 °C e inclui o zero; ali a subida não é clara.

A regressão supõe que o erro de um ano não depende do erro do ano anterior. Se um ano quente puxasse o seguinte (autocorrelação positiva), o intervalo sairia mais estreito do que deveria. Conferi os resíduos em ordem de ano: a autocorrelação com defasagem 1 deu -0,43 e o Durbin-Watson, 2,83 (perto de 2 quer dizer sem autocorrelação; abaixo de 2, positiva). Sem sinal de autocorrelação positiva, o intervalo não parece otimista por esse motivo; o valor negativo indica anos que alternam acima e abaixo da reta. Com só 15 anos, e o salto de 2019 para 2023 por causa dos anos sem medição, o teste tem pouca força.

A conta está na função `regressao` do `analise.py`, e os números saem em `resultados/08_tendencia.csv` e em `resultados/numeros.json` (`tend_max`, `tend_max_ic_min`, `tend_max_ic_max`, `tend_max_p`, `tend_max_r2`, `tend_max_autocorr`, `tend_max_dw`).

![Média das máximas de cada ano contra o normal, com reta de tendência](graficos/anomalia_anual.png)

## Consultas SQL

As duas consultas abaixo rodam a cada execução do `analise.py`.

A maior sequência de dias sem chuva ([`sql/06_sequencia_seca.sql`](sql/06_sequencia_seca.sql), sem os comentários do topo) usa CTE e função de janela. Cada dia seco recebe um número de ordem com `ROW_NUMBER()`. Enquanto os dias secos são seguidos, "número do dia menos número de ordem" fica igual, e esse valor junta a sequência num grupo (a técnica das "ilhas"). Um segundo `ROW_NUMBER()` por ano escolhe a sequência mais longa:

```sql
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
```

Resultado em `resultados/06_sequencia_seca.csv`: a maior sequência foi de 63 dias, de 14/06 a 15/08 de 2017.

A anomalia de cada mês (trecho de [`sql/02_anual.sql`](sql/02_anual.sql)) vem de `AVG(...) OVER (PARTITION BY mes)`, que calcula a média de cada mês do calendário em todos os anos sem agrupar as linhas:

```sql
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
```

O mesmo arquivo compara cada ano com a média dos anos anteriores usando `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`.

## Calendário de risco por setor

| Setor | Meses que pedem atenção | Uso sugerido |
|---|---|---|
| Energia | calor forte em janeiro, fevereiro, setembro, outubro e dezembro | distribuidoras podem esperar mais tardes de ar-condicionado em alta; vale tirar desses meses a manutenção programada da rede e reforçar a previsão de carga |
| Agro | ar seco de julho a outubro; a maior sequência sem chuva chegou a 63 dias (junho a agosto de 2017) | janela para irrigação, prevenção de queimadas e plantio só com água garantida |
| Logística | chuva forte de novembro a março; calor forte nos meses acima | folga nos prazos e rotas alternativas na chuva; refrigeração para carga sensível e pausas com água para as equipes de rua no calor |

O calendário completo está em `resultados/09_calendario_risco.csv` e na seção "Planejar" do painel.

## Restrições do levantamento

- Itapira fica a 60 km de Campinas, em área menos urbana. O número mostra a direção da região, sem ser a medida exata da cidade.
- 18 anos é pouco para falar em mudança do clima; o relatório descreve o que aconteceu nesse período.
- 2020 a 2022 têm poucas medições e ficaram fora da reta; 2024 e 2025 têm poucos meses com chuva completa.
- Os dados são brutos, sem a validação do INMET.
- A média das mínimas caiu um pouco (-0,36 °C por década, intervalo de 95% de -0,76 a 0,04, que inclui o zero). Pode ser efeito do ar mais seco, que esfria mais à noite, ou troca de sensor; estes dados não separam as duas coisas.

## Reprodução

Python 3.9 ou mais novo, com pandas, numpy e matplotlib (`python -m pip install pandas numpy matplotlib`).

Baixe os 18 arquivos anuais para `dados/` (PowerShell, na pasta do projeto). Cada um tem de 75 a 120 MB e o site corta a conexão às vezes; o `--retry` tenta de novo e o `-C -` continua de onde parou:

```powershell
mkdir dados
foreach ($ano in 2008..2025) {
  curl.exe -L -A "Mozilla/5.0" --retry 10 --retry-all-errors -C - -o "dados\$ano.zip" "https://portal.inmet.gov.br/uploads/dadoshistoricos/$ano.zip"
}
```

Depois, `python -I analise.py` (pouco mais de 1 minuto) gera `graficos/`, `resultados/` e `painel.html` e reescreve o bloco de medições deste README. Se o `-I` der "No module named pandas", use um ambiente virtual ou rode sem ele.

Ferramentas: SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.
