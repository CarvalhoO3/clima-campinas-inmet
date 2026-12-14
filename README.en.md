# Field report: INMET station A739 as a climate reference for Campinas, Brazil, 2008 to 2025

[Português](README.md) | English

Anyone planning power demand, irrigation or outdoor work around Campinas needs two answers: are afternoons getting hotter, and in which months do heat and dry air hit at the same time?

## Summary

1. At station A739 (Itapira, 60 km from Campinas), the average daily maximum temperature rose **1.10 °C per decade** from 2008 to 2025 (95% interval: 0.62 to 1.57 °C; p-value below 0.001).
2. A typical year went from 157 to 190 days with a maximum of 30 °C or more (2008-2016 vs. 2017-2025; 95% interval +10 to +59 days; p-value 0.021). Of the 4 measures compared between the two periods, only this one passes at 5%, and it does not pass a correction for 4 tests (threshold 0.0125). I read it as consistent with the rise in maximum temperatures, not as separate proof.
3. September and October combine strong heat and dry air in the same month, before the rainy season.

Charts and the month-by-month calendar are in the [dashboard](https://carvalhoo3.github.io/clima-campinas-inmet/painel.html) (in Portuguese).

![Heat calendar: each month against the normal for that month, 2008 to 2025](graficos/calendario_calor.png)

## Station and data

Campinas has no INMET automatic station. I used A739 (Itapira), 60 km from central Campinas at 635 m, the nearest one with a long record, and checked it against A726 (Piracicaba, 62 km).

Source: [INMET historical data](https://portal.inmet.gov.br/dadoshistoricos) (Brazil's National Institute of Meteorology), hourly readings, one zip file per year. INMET states the data is public and free ([official page](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet)) and names no license, so the federal open data policy applies ([Decree 8,777/2016](https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2016/decreto/d8777.htm), art. 2 III and art. 3 IV): free reuse with attribution. The readings are raw, without INMET validation. The raw files stay out of the repository.

## How the numbers are built

A day counts with 20 or more measured hours; a month counts with 80% complete days (174 of 216 months). In a usable month, hot days, dry days and rainfall are scaled from the measured days to the whole month. Each month is compared with the same month in other years, so missing months do not bias a year. Years with fewer than 8 usable months (2020 to 2022) are left out of the trend.

Eight commented SQL queries in [`sql/`](sql/) run on every execution. The longest dry spell ([`sql/06_sequencia_seca.sql`](sql/06_sequencia_seca.sql)) uses CTEs and the "gaps and islands" technique with `ROW_NUMBER()`; the monthly anomaly ([`sql/02_anual.sql`](sql/02_anual.sql)) uses `AVG(...) OVER (PARTITION BY mes)`, and each year is compared with the previous ones through `ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING`.

## Trend and tests

A linear regression in Python gives the slope per decade with a 95% interval and p-value. The residuals show no positive autocorrelation (lag-1 autocorrelation -0.43, Durbin-Watson 2.83), so the interval does not look too optimistic for that reason, although 15 years give this check little power.

The two 9-year periods are compared with a permutation test (10,000 random splits of the 18 years) and a bootstrap interval that resamples whole years:

| Measure | Change in a typical year | 95% interval | p-value |
|---|---|---|---|
| Days at 30 °C or more | +33.0 days | +10 to +59 | 0.021 |
| Days at 34 °C or more | +7.7 days | -7 to +22 | 0.327 |
| Days with humidity below 30% | +12.1 days | -12 to +37 | 0.417 |
| Yearly rainfall | +56.0 mm | -240 to +363 | 0.724 |

Source: `resultados/10_antes_depois.csv` (fixed seed). Differences come from unrounded values. These are 4 tests: only the 30 °C days pass at 5%, and a Bonferroni correction for 4 tests asks for a p-value below 0.0125.

## Decisions I made

- I picked Itapira over São Paulo's Mirante station, which has a more complete record but sits farther away, inside São Paulo city.
- I compared each month with itself across years instead of using plain yearly averages, which would depend on which months survived in each year.
- I left 2020 to 2022 out of the trend line instead of filling the gaps with estimates.
- The first version of this report led with "25 to 33 days at 34 °C". Once I ran the permutation test, that interval crossed zero, so I took it out of the summary; it stays in the measurements and the test table. I put the 30 °C days in its place, chosen after seeing the test result. With 4 measures tested and no pass under the correction for 4 tests, that number reads as consistent with the trend in maximum temperatures, which remains the main finding.

## Next steps

- Compare with the Cepagri/Unicamp station inside Campinas, if its record is available under an open license.
- Count heat waves (3 or more days in a row at 34 °C or more) with the same islands technique used for dry spells.
- Fit the trend with a monthly model that keeps the years with gaps.

## Limits

Itapira is 60 km from Campinas and less urban, so the result shows the regional direction. 18 years is a short period for climate change claims, and 9 years per period only lets large differences pass the test.

## Reproduction

Download the 18 yearly files into `dados/` (PowerShell commands in the Portuguese README), then:

```
python -m pip install pandas numpy matplotlib
python -I analise.py
```

Tools: SQL (SQLite), Python, pandas, numpy, matplotlib, HTML/CSS/JavaScript. Code under the [MIT license](LICENSE).
