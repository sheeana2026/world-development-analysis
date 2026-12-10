# World Development Panel Analysis

Exploratory and quantitative analysis of World Bank development indicators, 1990–2024.

## Question
Investigating any trends or correlations involving unemployment, life expectancy and contraceptive prevalence

## Data
Pulled from the [World Bank Indicators API](https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api) (no key required):

| Indicator | Code |
|---|---|
| GDP per capita, PPP (constant intl $) | `NY.GDP.PCAP.PP.KD` |
| Life expectancy at birth | `SP.DYN.LE00.IN` |
| Population | `SP.POP.TOTL` |
| Unemployment (% of labour force) | `SL.UEM.TOTL.ZS` |
| Urban population (% of total) | `SP.URB.TOTL.IN.ZS` |
| Contraceptive prevalence, any method | `SP.DYN.CONU.ZS` |

Source: World Bank, World Development Indicators, licensed CC BY 4.0.

## Key findings
<!-- 3–5 bullet points, each with a chart from figures/ -->

## How to reproduce
```bash
pip install -r requirements.txt
python src/fetch_worldbank.py
```
Then run the notebooks in `notebooks/` in order.

## Project structure
```
data/raw/         raw API downloads (not committed)
data/processed/   cleaned long and wide panels (not committed)
notebooks/        analysis notebooks
src/              reusable code
figures/          charts used in this README
```
