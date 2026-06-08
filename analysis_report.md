# Austria Tourism Dashboard Analysis

## Data preparation

The semicolon-separated source files were combined into `combined_overnights_austria.csv`. The fact table was joined to the month, origin, and Austrian-region lookup tables. Austrian and German origin subregions were consolidated into country-level origin markets for clearer dashboard storytelling.

Winter is defined as November to April. Summer is defined as May to October. Since the source ends in March 2025, the latest complete comparable periods are **Winter 2023/24** and **Summer 2024**.

## Main message

Summer tourism performs better than winter tourism in the latest complete comparison. Summer 2024 reached **81.6m overnight stays**, compared with **71.1m** in Winter 2023/24. That is a summer advantage of **10.5m** overnight stays, or **+14.8%** versus winter.

## Highlights

- **Top origin market:** Germany with 31.7m summer overnight stays.
- **Most important region:** Tyrol with 22.7m summer overnight stays, equal to 27.8% of the national summer total.
- **Best story angle:** Austria's summer offer combines high-volume Alpine regions, cities, lakes, and strong nearby origin markets, making summer the stronger season for overnight-stay promotion.

## Dashboard widgets / screenshots

![Season head-to-head](screenshots/season-compare.png)

![Top summer origin markets](screenshots/origins.png)

![Regional comparison](screenshots/regions.png)

![Seasonal trend](screenshots/trend.png)

## Files

- `dashboard.html` - one-page dashboard.
- `combined_overnights_austria.csv` - combined analysis dataset.
- `screenshots/*.png` - dashboard visual screenshots for the report.
- `widgets/*.svg` - source chart widgets.
