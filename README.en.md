# Field report: INMET station A739 as a climate reference for Campinas, Brazil, 2008 to 2025

[Português](README.md) | English

## Summary

1. At station A739 (Itapira, 60 km from Campinas), the average daily maximum temperature rose **1.10 °C per decade** from 2008 to 2025 (95% interval: 0.62 to 1.57 °C).
2. A typical year went from 25 to 33 days with a maximum of 34 °C or more (2008-2016 vs. 2017-2025) and from 100 to 112 days with humidity below 30%. Rainfall stayed similar.
3. September and October combine strong heat and dry air in the same month, before the rainy season.

Charts and the month-by-month calendar are in the [dashboard](https://carvalhoo3.github.io/clima-campinas-inmet/painel.html) (in Portuguese).

![Heat calendar: each month against the normal for that month, 2008 to 2025](graficos/calendario_calor.png)

## Station

Campinas has no INMET automatic station. I used A739 (Itapira), 60 km from central Campinas at 635 m, the nearest one with a long record, and checked it against A726 (Piracicaba, 62 km).

## Data source

[INMET historical data](https://portal.inmet.gov.br/dadoshistoricos) (Brazil's National Institute of Meteorology): hourly readings, one zip file per year. INMET states the data is public and free ([official page](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)) and names no license, so the federal open data policy applies ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2 III and art. 3 IV): free reuse with attribution. The readings are raw, without INMET validation.

## Quality control and procedure

A day counts with 20 or more measured hours; a month counts with 80% complete days (174 of 216 months). Each month is compared with the same month in other years, so missing months do not bias a year. Years with fewer than 8 usable months (2020 to 2022) are left out of the trend. Eight commented SQL queries in [`sql/`](sql/) use CTEs and window functions (`ROW_NUMBER`, `AVG ... OVER`).

## Trend

A linear regression in Python gives the slope per decade with a 95% interval and p-value. The residuals show no positive autocorrelation (lag-1 autocorrelation -0.43, Durbin-Watson 2.83), so the interval does not look too optimistic for that reason, although 15 years give this check little power.

## Limits

Itapira is 60 km from Campinas and less urban, so the result shows the regional direction. 18 years is a short period for climate change claims.

## Reproduction

Download the 18 yearly files into `dados/` (PowerShell commands in the Portuguese README), then:

```
python -m pip install pandas numpy matplotlib
python -I analise.py
```

Tools: SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript.
