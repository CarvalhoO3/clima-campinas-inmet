# Climate around Campinas, Brazil: hotter, drier, and when it matters

[Português](README.md) | English

**Question:** is the Campinas region (measured at the INMET station in Itapira) getting hotter and drier, and in which months does it matter for people who plan energy, farming and deliveries?

## Result in 30 seconds

1. At the nearest INMET weather station with a long record (Itapira, 60 km from Campinas), the average daily maximum temperature rose **1.10 °C per decade** from 2008 to 2025 (95% interval: 0.62 to 1.57 °C).
2. A typical year went from 25 to 33 days with a maximum of 34 °C or more (2008-2016 vs. 2017-2025), and from 100 to 112 days with humidity below 30%.
3. September and October combine strong heat and dry air in the same month, before the rainy season.

**[Open the dashboard](https://carvalhoo3.github.io/clima-campinas-inmet/painel.html)** (in Portuguese)

![Heat calendar: each month against the normal for that month, 2008 to 2025](graficos/calendario_calor.png)

## Data

- **Source:** [INMET historical data](https://portal.inmet.gov.br/dadoshistoricos) (Brazil's National Institute of Meteorology), hourly readings from automatic stations, one zip file per year, 2008 to 2025.
- **License:** INMET states the data is public and free ([official page](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)). The page names no license, so the federal open data policy applies ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2 III and art. 3 IV): free reuse with attribution.
- **Station:** Campinas has no INMET automatic station. The analysis uses A739 (Itapira) and checks it against A726 (Piracicaba, 62 km).

## What was done

- Python reads the zip files without extracting them and loads the hourly readings into SQLite.
- 8 commented SQL queries in [`sql/`](sql/) turn hours into days, months and years, with CTEs and window functions (`ROW_NUMBER`, `AVG ... OVER`). Missing months are handled by comparing each month with the same month in other years.
- A linear regression in Python, with a 95% confidence interval and p-value, measures the trend per decade. The residuals show no positive autocorrelation (lag-1 autocorrelation -0.43, Durbin-Watson 2.83), so the interval does not look too optimistic for that reason, although 15 years give this check little power.
- Output: 9 tables in [`resultados/`](resultados/), 6 charts in [`graficos/`](graficos/), `numeros.json` and a one-page dashboard.

## Limits

Itapira is 60 km from Campinas and less urban, so the result shows the regional direction. 18 years is a short period for climate change claims. 2020 to 2022 had too few readings and were left out of the trend. The data is raw, without INMET validation.

## How to run

Download the 18 yearly files into `dados/` (PowerShell commands in the Portuguese README), then:

```
python -m pip install pandas numpy matplotlib
python -I analise.py
```

## Tools

SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.
