# Clima da região de Campinas: mais quente, mais seco e quando isso pesa

Português | [English](README.en.md)

**Pergunta:** a região de Campinas (medida pela estação do INMET em Itapira) está ficando mais quente e mais seca, e em que meses isso pesa para quem planeja energia, lavoura e entregas?

## Resultado em 30 segundos

1. Na estação do INMET mais próxima com série longa (Itapira, a 60 km), a média das temperaturas máximas subiu **1,10 °C por década** de 2008 a 2025 (intervalo de 95%: 0,62 a 1,57 °C).
2. Um ano típico passou de 25 para 33 dias com máxima de 34 °C ou mais (2008 a 2016 contra 2017 a 2025), e de 100 para 112 dias com umidade abaixo de 30%.
3. Setembro e outubro juntam calor forte e ar seco no mesmo mês, antes das chuvas: é ali que energia, lavoura e entregas precisam de plano.

**[Ver o painel](https://carvalhoo3.github.io/clima-campinas-inmet/painel.html)**

![Calendário de calor: cada mês contra o normal daquele mês, 2008 a 2025](graficos/calendario_calor.png)

Projeto de portfólio de análise de dados com as medições de hora em hora das estações automáticas do INMET.

## O que o projeto responde

1. A temperatura está subindo? Quanto por década, e com que margem de erro?
2. Quantos dias de 30 °C e de 34 °C ou mais um ano típico tem hoje, contra 2008 a 2016?
3. Em que meses o calor extremo e o ar seco (umidade abaixo de 30%) se concentram?
4. A chuva diminuiu ou o que mudou foi a umidade do ar?
5. Um calendário de risco mês a mês para quem planeja o ano.

## Dados

- **Fonte:** [Dados históricos do INMET](https://portal.inmet.gov.br/dadoshistoricos) (Instituto Nacional de Meteorologia). Um arquivo zip por ano, com um CSV por estação automática e uma linha por hora.
- **Licença:** a [página do INMET sobre os dados](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet) diz que "os dados coletados pelo Inmet são públicos e podem ser acessados gratuitamente". A página não nomeia uma licença. Vale então o [Decreto 8.777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), da política de dados abertos do governo federal (art. 2º, III, e art. 3º, IV): uso livre, citando a fonte. A mesma página do INMET avisa que os dados das estações automáticas são brutos, sem validação, e que o uso é de responsabilidade de quem usa.
- **Estação:** Campinas não tem estação automática do INMET. Usei a A739 (Itapira), a 60 km do centro de Campinas e a 635 m de altitude, a mais próxima com série longa. A A726 (Piracicaba, 62 km) serve de conferência. A A701 (São Paulo, Mirante) tem série completa, mas fica mais longe e no meio da cidade grande; a A744 (Bragança Paulista) tem série curta.
- **Período:** 2008 a 2025, 18 arquivos anuais.
- **Colunas usadas:** data, hora, chuva, temperatura, máxima e mínima da hora, umidade e umidade mínima da hora. A hora vem em UTC e foi convertida para a de Brasília (UTC-3).

Os zips (1,7 GB) e o banco SQLite montado a partir deles não vão para o repositório. Ficam só os resultados agregados.

## Cuidados com as falhas

Estação automática fica dias ou meses sem medir. Se a conta ignorar isso, um ano sem dezembro e janeiro parece mais frio só porque faltaram os meses quentes. As regras:

- **Dia completo:** 20 horas ou mais com temperatura e umidade medidas. Para a chuva do dia, as 24 horas.
- **Mês aproveitado:** 80% ou mais dos dias completos. Foram 174 de 216 meses (81%).
- **Cada mês contra ele mesmo:** a média das máximas de cada mês é comparada com a média do mesmo mês em todos os anos (a "anomalia"). O valor do ano é a média das anomalias dos meses aproveitados. Assim um mês que faltou não puxa o ano para cima nem para baixo.
- **Ano na tendência:** 8 meses aproveitados ou mais. Ficaram de fora 2020, 2021 e 2022 (a estação ficou parada boa parte desses anos).
- **Antes e depois:** 2008 a 2016 contra 2017 a 2025, mês a mês, cada um com a média dos anos em que aquele mês foi aproveitado. O "ano típico" soma as médias dos 12 meses.
- **Leituras impossíveis** (chuva acima de 150 mm numa hora, temperatura fora de -5 a 45 °C, umidade fora de 1 a 100%) viram vazio. O script mostra, ano a ano, quantas horas vieram repetidas, vazias ou fora da faixa.

## O que foi feito

1. **Leitura:** o `analise.py` abre cada zip sem extrair, lê só as duas estações e grava as horas num banco SQLite.
2. **SQL:** 8 consultas comentadas na pasta [`sql/`](sql/), executadas pelo script:
   - `base_dias.sql`: transforma horas em dias (média, máxima, mínima, umidade mínima, chuva) e marca o dia completo
   - `01_cobertura.sql`: dias e meses aproveitados por estação e ano
   - `02_anual.sql`: anomalia de cada ano, dias quentes e extremos
   - `03_calendario.sql`: o calendário mês x ano
   - `04_mes_a_mes.sql`: médias por mês e a comparação 2008-2016 x 2017-2025
   - `05_dias_mais_quentes.sql`: os 15 dias mais quentes, com posição geral e por ano
   - `06_sequencia_seca.sql`: maior sequência de dias sem chuva em cada ano
   - `07_estacoes.sql`: a mesma anomalia para as duas estações
3. **Estatística em Python:** regressão linear da anomalia de cada ano contra o ano, com inclinação por década, intervalo de 95% e valor-p (distribuição t de Student escrita no próprio script, sem scipy).
4. **Saídas:** 9 tabelas em [`resultados/`](resultados/), 6 gráficos em [`graficos/`](graficos/), `numeros.json`, `conclusoes.md` e o `painel.html`.

## SQL em destaque

As duas consultas abaixo estão nos arquivos da pasta [`sql/`](sql/) e rodam a cada execução do `analise.py`.

**CTE com função de janela: a maior sequência de dias sem chuva** ([`sql/06_sequencia_seca.sql`](sql/06_sequencia_seca.sql), arquivo inteiro sem os comentários do topo). Cada dia seco recebe um número de ordem com `ROW_NUMBER()`. Enquanto os dias secos são seguidos, "número do dia menos número de ordem" fica igual, e esse valor junta a sequência num grupo (a técnica das "ilhas"). Um segundo `ROW_NUMBER()` por ano escolhe a sequência mais longa de cada ano.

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

O resultado está em `resultados/06_sequencia_seca.csv`: a maior sequência foi de 63 dias, de 14/06 a 15/08 de 2017.

**Média de janela: cada mês contra ele mesmo** (trecho de [`sql/02_anual.sql`](sql/02_anual.sql)). `AVG(...) OVER (PARTITION BY mes)` calcula a média de cada mês do calendário em todos os anos, sem agrupar as linhas, e a diferença vira a anomalia do mês:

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

## Estatística: a regressão, em palavras simples

Para cada ano aproveitado há um número: quanto a média das máximas ficou acima ou abaixo do normal. A regressão traça a reta que melhor passa por esses 15 pontos. A inclinação da reta, vezes 10, é o quanto a temperatura sobe por década. O intervalo de 95% é a faixa em que a inclinação verdadeira deve estar, dado o quanto os anos variam em volta da reta. Como a faixa inteira (0,62 a 1,57 °C) fica acima de zero, dá para dizer que as máximas subiram nesse período. O valor-p, menor que 0,001, diz o mesmo: uma subida desse tamanho seria muito improvável se a temperatura estivesse parada e só variasse ao acaso. A reta explica 66% da variação entre os anos (R² de 0,66). Na temperatura média, o intervalo vai de -0,15 a 0,55 °C e inclui o zero: ali a subida não é clara.

A regressão supõe que o erro de um ano não depende do erro do ano anterior. Se um ano quente puxasse o seguinte (autocorrelação positiva), o intervalo de 95% sairia otimista, mais estreito do que deveria. Conferi os resíduos em ordem de ano: a autocorrelação com defasagem 1 deu -0,43 e o Durbin-Watson, 2,83 (perto de 2 quer dizer sem autocorrelação; abaixo de 2, positiva). Não há sinal de autocorrelação positiva, então o intervalo não parece otimista por esse motivo. O valor negativo indica anos que alternam acima e abaixo da reta. Com só 15 anos, e o salto de 2019 para 2023 por causa dos anos sem medição, esse teste tem pouca força.

A conta está no `analise.py` (função `regressao`, com a distribuição t de Student escrita à mão), e os números saem em `resultados/08_tendencia.csv` e em `resultados/numeros.json` (`tend_max`, `tend_max_ic_min`, `tend_max_ic_max`, `tend_max_p`, `tend_max_r2`, `tend_max_autocorr`, `tend_max_dw`).

![Média das máximas de cada ano contra o normal, com reta de tendência](graficos/anomalia_anual.png)

## Conclusões

Números gerados pelo `analise.py` (também em `resultados/conclusoes.md`):

<!-- CONCLUSOES:INICIO -->
1. Mais quente, sim: na estação A739 (Itapira, a 60 km de Campinas), a média das temperaturas máximas subiu +1,10 °C por década de 2008 a 2025 (regressão linear com 15 anos; intervalo de 95%: 0,62 a 1,57 °C; valor-p menor que 0,001). Os 3 anos mais quentes da série foram 2024, 2025 e 2019.
2. A estação de Piracicaba (62 km) mostra a mesma direção: +0,81 °C por década nas máximas (95%: 0,24 a 1,39). A temperatura média subiu menos (+0,20 °C por década, 95%: -0,15 a 0,55) e a média das mínimas não subiu (-0,36 °C por década, 95%: -0,76 a 0,04): o aumento aparece nas horas mais quentes do dia.
3. Um ano típico de 2017 a 2025 teve 189 dias com máxima de 30 °C ou mais, contra 157 em 2008 a 2016, e 33 dias de 34 °C ou mais, contra 25. Os meses que mais ganharam dias de 30 °C foram março, setembro e maio (+8,1, +6,7 e +5,0 dias por mês).
4. O calor extremo pesa no fim do inverno e na primavera: outubro e setembro têm mais dias de 34 °C ou mais (6,3 e 5,0 por mês, em média), e todos os 15 dias mais quentes da série caíram entre setembro e novembro. O recorde foi 39,6 °C em 26/09/2023, com umidade mínima de 18%.
5. Mais seco no ar, não na chuva: os dias com umidade abaixo de 30% (nível de atenção) passaram de 100 para 112 num ano típico, concentrados em agosto, setembro e julho (20,5, 18,4 e 16,5 dias por mês). A chuva de um ano típico ficou parecida (1.374 mm antes, 1.429 mm depois); janeiro, fevereiro, março, novembro e dezembro juntam 70% dela. A maior sequência sem chuva foi de 63 dias, de 14/06 a 15/08 de 2017.
6. Calendário de risco para planejar: calor forte em janeiro, fevereiro, setembro, outubro e dezembro; ar seco em julho, agosto, setembro e outubro; chuva forte em janeiro, fevereiro, março, novembro e dezembro. Setembro e outubro somam calor forte e ar seco no mesmo mês.
<!-- CONCLUSOES:FIM -->

## Recomendação para quem planeja em Campinas

- **Energia:** distribuidoras de energia podem esperar mais tardes de calor forte, com o uso de ar-condicionado em alta, nos meses que o calendário marca (janeiro, fevereiro, setembro, outubro e dezembro). Vale tirar a manutenção programada da rede desses meses e reforçar a previsão de carga neles.
- **Agro:** para quem planta ou pesquisa no entorno, como os produtores da região, o ar seco vai de julho a outubro, e a maior sequência sem chuva da série chegou a 63 dias (junho a agosto de 2017). É a janela para irrigação, prevenção de queimadas e plantio só com água garantida.
- **Logística:** chuva forte de novembro a março pede folga nos prazos e rotas alternativas. Nos meses de calor forte, carga sensível precisa de refrigeração e as equipes de rua, de pausas e água.

O calendário completo está em `resultados/09_calendario_risco.csv` e na seção "Planejar" do painel.

## Limites

- Itapira fica a 60 km de Campinas, em área menos urbana. O número mostra a direção da região, sem ser a medida exata da cidade.
- 18 anos é pouco para falar em mudança do clima. A análise descreve o que aconteceu nesse período.
- 2020 a 2022 têm poucas medições e ficaram fora da reta; 2024 e 2025 têm poucos meses com chuva completa.
- Os dados são brutos, sem a validação do INMET.
- A média das mínimas caiu um pouco (-0,36 °C por década, com intervalo de 95% de -0,76 a 0,04, que inclui o zero). Pode ser efeito do ar mais seco, que esfria mais à noite, ou de troca de sensor. Não dá para separar as duas coisas com estes dados.

## Como rodar

Precisa de Python 3.9 ou mais novo, com pandas, numpy e matplotlib:

```
python -m pip install pandas numpy matplotlib
```

O `-I` nos comandos abaixo faz o Python ignorar pacotes instalados só para o seu usuário. Se aparecer "No module named pandas", instale num ambiente virtual (`python -m venv .venv`, ative e rode o pip de novo) ou rode sem o `-I`.

Baixe os 18 arquivos anuais para a pasta `dados/` (PowerShell, dentro da pasta do projeto). Cada um tem de 75 a 120 MB e o site corta a conexão às vezes; o `--retry` tenta de novo e o `-C -` continua de onde parou:

```powershell
mkdir dados
foreach ($ano in 2008..2025) {
  curl.exe -L -A "Mozilla/5.0" --retry 10 --retry-all-errors -C - -o "dados\$ano.zip" "https://portal.inmet.gov.br/uploads/dadoshistoricos/$ano.zip"
}
```

Depois rode (leva pouco mais de 1 minuto):

```
python -I analise.py
```

O comando gera `graficos/`, `resultados/` e `painel.html`, e atualiza as conclusões deste README.

## Ferramentas

SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.
