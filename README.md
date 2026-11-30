# PriceWise

PriceWise is a local pricing decision-support demo for small product sellers. It compares user-entered prices and volume assumptions. It does not choose a guaranteed optimal price or forecast demand.

## Run it

Requires Python 3.10 or newer. No third-party packages or internet connection are required.

1. Keep `app.py`, `pricing.py`, `products.json`, and `index.html` together.
2. Run `python app.py` from this folder.
3. Open `http://127.0.0.1:8765` in a browser. If that port is busy, run `python app.py --port 8766` and open the matching address.
4. Stop the local server with Ctrl+C.

## Pricing logic

Financial calculations live in `pricing.py` and are returned by the local Python API. For a scenario price `P`, current price `P0`, and selected elasticity `e`, the initial volume response is `(P / P0) ** e - 1`. The three example elasticities are illustrative starting assumptions: balanced `-1.2`, price-sensitive `-2.0`, and quality-oriented `-0.6`. Change each scenario's volume response directly to compare another assumption.

**The historical CSV is used to provide market price benchmarks, such as typical price ranges, and to flag products with limited or widely varying price data. It does not contain sales quantities, so it cannot estimate price elasticity.**

Gross contribution per unit is `selling price - unit cost - extra variable cost`. Scenario net profit is total contribution minus entered monthly fixed costs. Break-even units are reported for every scenario only when contribution per unit is positive. Competitor position is calculated from the average of the prices the user enters.

The brief is explicitly rule-based. It updates when the inputs change, and explains which metrics, assumptions, selected customer profile, and data-quality limits affect its recommendation.

## Product catalog and data limits

`products.json` was derived from the user-provided `product_catalog.csv` summary. Non-product/service rows and median prices below £0.01 were filtered. Names were normalized for whitespace and case; duplicate names were merged. Because only aggregate medians were supplied, a duplicate group's median is an approximate transaction-count-weighted median of its listed medians, not a recomputation from raw sales. Transaction counts are combined, price ranges are combined, and the latest observed date is retained.

The source observations end in 2011. The app flags low transaction counts (10 or fewer), older observations (before June 2011), wide historical price ranges, and premium tests beyond the observed maximum. These warnings do not establish that a product is currently available. The source does not state tax treatment; enter selling prices and costs on a consistent VAT basis. Currency is shown as GBP because this is a UK retail dataset; confirm currency and VAT basis for any real business use.

## Group Members

| Name | Email |
|---|---|
| Changwei Yuan | [cyuan@eada.net](mailto:cyuan@eada.net) |
| Sarvin Kalantari bengar | [skalantaribengar@eada.net](mailto:skalantaribengar@eada.net) |
| Sean Addison Smyth | [saddisonsmyth@eada.net](mailto:saddisonsmyth@eada.net) |
| Lila Carolina Emelinckx | [lemelinckx@eada.net](mailto:lemelinckx@eada.net) |
#
> [!NOTE]
> **Project scope clarification:** During early planning, we explored whether the historical retail data could help predict how price changes affect sales. After reviewing the available data, we refined the project into a pricing decision-support tool. The dataset provides historical price references, while price-change scenarios use clearly stated assumptions. This keeps the app’s results aligned with what the data can support.
