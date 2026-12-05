# Chapter 2: The data plan

## In one breath

We have every bill for ten years of medicine buying: what was bought, from whom, for how much, and when it arrived. We can already tell when we paid more than we usually do. To tell whether we paid more than *other buyers* did, we need someone else's bills, and to tell whether prices fell because of a cheaper currency, we need the exchange rates. The losing quotes from other sellers were never kept, so those get pretend numbers with a "pretend" sticker.

## What the data already has

The SCMS file ([source](../data/README.md), US government open data) is committed in this repo: 10,324 purchase lines, scheduled deliveries May 2006 to December 2015, 43 countries, 73 vendor names, 88 manufacturing sites, 86 molecules or test types.

| Area | Fields | Used in |
|---|---|---|
| Price | quantity, line value, pack price, unit price, brand (71% of lines "Generic") | Price benchmarks, award scenario (done) |
| Cost to deliver | delivery terms, shipment mode, weight, freight, insurance | Landed cost (done); freight mode choice (Dec 29) |
| Time | quote, PO, scheduled, delivered and recorded dates | On-time, lead time (done); late-delivery prediction (Dec 30) |
| Who and where | vendor, manufacturing site, country, managed by, direct vs warehouse | Scorecard (done); Kraljic supply risk (Dec 28) |

The audit is done (chapter 2 row in the [README](../README.md)): value = quantity x price checks, text in number fields, freight recorded 4 ways, direct vs warehouse lines.

## What a real procurement agency would also have, and where it comes from

| # | Missing | Needed for | Source | Real or simulated |
|---|---|---|---|---|
| 1 | Outside price benchmark (what other buyers paid for the same product) | "Are we overpaying the market, or only our own average?" (Dec 28-30) | Global Fund Price & Quality Reporting, *Transaction Summary* view (ARVs, HIV tests and other health products, with supplier, unit cost and shipping cost). Exported by hand; only item-level medians go in the repo, with attribution | **Real** (manual export) |
| 2 | Exchange rates of supplier countries | Next year's price forecast (Dec 30): do generic prices fall when the rupee weakens? | [datasets/exchange-rates](https://github.com/datasets/exchange-rates): Indian rupee per $1 went from 45.2 (2006 average) to 64.1 (2015), South African rand from 6.8 to 12.8 | **Real** |
| 3 | Inflation | Prices in constant dollars (Dec 30) | [datasets/cpi-us](https://github.com/datasets/cpi-us), US CPI from the Bureau of Labor Statistics: +17.6% from 2006 to 2015 (annual averages) | **Real** |
| 4 | Patients on treatment per country | Does order volume follow patient numbers? (chapter 5, optional) | UNAIDS estimates, as published by Our World in Data (CSV per indicator), downloaded by hand if used | **Real** (optional) |
| 5 | Supply risk inputs for the Kraljic matrix | Kraljic (Dec 28) | Already in the data: vendors per item, top vendor's share, manufacturing sites per item, on-time spread | **Real** |
| 6 | Freight by mode with weight | Air vs ocean vs truck (Dec 29) | Already in the data (lines where weight and freight are recorded on the line) | **Real** |
| 7 | Losing bids (the quotes that didn't win) | How much negotiation room there was | Seeded quotes around the winning price | **Simulated** |
| 8 | Contract terms (price validity, volume commitments) | Award rules, startup vs big company (January) | Stated assumptions | **Simulated** |
| 9 | Quality rejections and recalls | Supplier scorecard quality column | Seeded rejection rate per vendor | **Simulated** |

## Sources checked

Checked on December 5, 2026.

| Source | What it is | Licence / terms | Result |
|---|---|---|---|
| [datasets/exchange-rates](https://github.com/datasets/exchange-rates) | Daily rates per $1 for 22 currencies incl. India, South Africa, Euro, UK; source Federal Reserve Bank of St. Louis | ODC-PDDL 1.0 (public domain) | Downloaded; covers 2006-2015 in full |
| [datasets/cpi-us](https://github.com/datasets/cpi-us) | Monthly US CPI and inflation from 1913 | ODC-PDDL 1.0 | Downloaded |
| [Global Fund Price & Quality Reporting](https://www.theglobalfund.org/en/sourcing-management/price-quality-reporting/) | Transactions reported by Global Fund-supported programmes: ARVs, anti-malaria, TB, hepatitis medicines, diagnostic tests, nets; shown in public Tableau views (Price Reference Report, Transaction Summary) | The Global Fund's [terms of use](https://www.theglobalfund.org/en/legal/terms-of-use/) license site information under CC BY-NC 4.0 (revocable, attribution to the Global Fund); the terms don't name PQR data or the views' site directly | No direct file link; the views are interactive. Plan: export the transaction list by hand, raw export stays out of the repo, only summary medians are committed, non-commercial portfolio use, source credited |
| [Our World in Data: ART coverage](https://ourworldindata.org/grapher/antiretroviral-therapy-coverage-among-people-living-with-hiv) | UNAIDS estimates by country and year | OWID charts are CC BY 4.0; underlying UNAIDS data has its own terms | Not downloaded; optional |

## Rules for the simulated data

- Generated by `data/simulated/make_simulated.py` (built in procurement week) with a fixed seed.
- Assumptions listed in the script and `data/simulated/README.md`: number of losing quotes per award and their spread above the winning price, rejection rate per vendor, contract terms.
- Every table, chart and number that uses it says "simulated". The headline ($35-38M paid above benchmark) stays on real data.

## Manual downloads, and when

By Mon Dec 28: the Global Fund PQR transaction list for HIV medicines and HIV tests, 2006-2015 (from the Transaction Summary view on the Price & Quality Reporting page). Optional: the OWID ART coverage CSV.
