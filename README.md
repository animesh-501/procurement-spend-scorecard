# Procurement Spend Analysis & Supplier Scorecard

**Where is money leaking, and which suppliers need attention?** This project analyzes $1.63B of purchases (10,324 purchase lines, 72 vendors, 2006–2015). It benchmarks every price against what the same item cost from other purchases, and scores each major supplier on price and delivery. A second part builds a [Plan for Every Part](pfep/README.md) with MRP planning from the same lines.

![Project summary chart](assets/social-preview.png)

`SQL (DuckDB)` `Python` `pandas` `SciPy` `matplotlib`

## Case map

The project is written up as a company case: a global health procurement agency whose head of sourcing asks where it is overpaying, which suppliers need attention, and how much stock clinics need ([chapter 1](case-study/01_company_and_question.md)).

| # | Chapter | Status | Result so far |
|---|---|---|---|
| 1 | Company and question | Done | Head of sourcing: renegotiate or fix delivery, re-award volume, how much stock to hold |
| 2 | Data audit | Done | Freight recorded 4 ways; warehouse lines separated from direct. [Data plan](case-study/02_data_plan.md): outside price benchmark (Global Fund), exchange rates and inflation from public data |
| 3 | What happened | Done | $35–38M paid above each item's median price; top 5 vendors 73% of direct spend |
| 4 | Why | Done | A few items and suppliers carry the excess; landed cost changes no supplier's tier |
| 5 | What will happen | Partly there | Lead time 109 days median, ±68; price and lateness forecasts next |
| 6 | What to do | Done | Supplier tiers; re-award saves $5.0M; MRP on booked orders 99% fill |
| 7 | What failed | Partly there | Same-terms benchmark retired; on last year's prices re-award saves $0.5M |
| 8 | Rollout and monitoring | Partly there | Recommendations ranked |
| 9 | Startup vs big company | To do | |
| 10 | Dashboard and summary | Partly there | Tableau supplier scorecard pack built, not yet published |

---

## Summary

| | |
|---|---|
| **Price variance** | **$35–38M** paid above each item's median that year: $35M on goods price, $38M on landed cost with freight and insurance (2.2–2.3% of spend) |
| **Where it sits** | 5 vendors with 8% of scorecard spend account for **$11.5M**, a third of it |
| **Delivery risk** | The 2 largest suppliers (44% of direct spend) delivered only **86–87%** of lines on time |
| **Concentration** | Top 5 vendors = **73%** of direct spend |
| **Benchmark supplier** | Mylan: **11% below** median price *and* 99.4% on time, on $72M of spend |
| **Re-award** | Moving multi-vendor volume to the cheapest vendor that's 95%+ on time, capped at 60% per vendor, saves **$5.0M** at same-year prices and **$0.5M** when decided on last year's prices ([details](#re-awarding-volume)) |
| **Planning (PFEP)** | 33 items carry 98% of spend and need stock. In a replay of the following year, planning on booked country orders shipped **99%** of demand from stock, against 69–78% with fixed safety stock ([details](#plan-for-every-part)) |

![Supplier scorecard](charts/03_supplier_scorecard.png)

**Recommendations**
1. **Renegotiate the five "Fix price" vendors first.** AbbVie Logistics (31% above benchmark, $7.6M excess) and S. Buys Wholesaler (50% above, $3.2M) are the big two. Their delivery is fine, so price is the only conversation.
2. **Put the "Fix delivery" vendors on a delivery performance plan.** Orgenics, Aurobindo and Cipla price at or near the median, but 13–14% of their lines arrive late. Aurobindo and Cipla average 36 and 41 days late when they miss. With 52% of scorecard spend between them, this is the biggest service risk.
3. **Use Mylan's terms as the reference when negotiating.** It's the only large supplier that is both cheaper than benchmark and reliably on time.
4. **Benchmark on landed cost.** Adding freight and insurance raises the total to $38M, and every supplier stays in the same tier. The price conversations above still hold once delivery costs are counted. An earlier benchmark that compared only purchases under the same delivery terms gave $24M. Most of that drop came from how it was built, so I've stopped using it as a floor (see [Landed cost](#landed-cost)).
5. **Re-award on current quotes, and expect negotiation to do most of the work.** Only $15.6M of the $38M sits in items that had a second direct vendor that year. Shifting that volume to the cheapest reliable vendor saves $5.0M under sensible caps, about half of it on Efavirenz. Decided on last year's prices it saves $0.5M, because last year's cheapest vendor was still the cheapest only 61% of the time (see [Re-awarding volume](#re-awarding-volume)).

---

## Price variance

Every purchase line is compared to the median pack price paid for **the same item in the same year**. This uses only items bought at least 5 times that year, which covers 98% of spend. "Excess" is what was paid above that median, which is the saving if every above-median purchase had been made at the median.

![Price variance by item](charts/04_price_variance_items.png)

| Benchmark | Excess paid | % of spend compared |
|---|---|---|
| Item median price, same year | $35.2M | 2.2% |
| Item median **landed cost** (goods + freight + insurance), same year | $38.0M | 2.3% |
| Item median price, same year and same delivery terms (retired, see below) | $24.3M | 1.5% |

The biggest item is Lopinavir/Ritonavir at $8.3M on price and $8.0M landed. Purchases from AbbVie under FCA cost about $61 a pack in 2013–2015, while the landed median was $20–25 and freight added about $1 a pack. Delivery terms don't explain that gap.

---

## Supplier scorecard

24 vendors with 20+ direct deliveries, covering 98% of direct spend. I used explicit thresholds instead of a weighted composite score, so each tier says what's wrong:

| Tier | Rule | Vendors | Share of spend | Excess paid |
|---|---|---|---|---|
| Preferred | price index ≤ 1.05 and ≥ 95% on time | 15 | 40% | $2.6M |
| Fix delivery | under 95% on time | 4 | 52% | $6.9M |
| Fix price | price index > 1.05 | 5 | 8% | $11.5M |

**Price index** = what the vendor charged ÷ what the same items would have cost at benchmark. 1.10 means 10% above. Full scorecard with lead times and freight in [`outputs/supplier_scorecard.csv`](outputs/supplier_scorecard.csv).

![Vendor pareto](charts/02_vendor_pareto.png)

---

## Landed cost

The price index compares goods prices only. Under EXW and FCA the buyer pays freight on top, while under DDP and CIP the supplier delivers and the freight is in the price. So I rebuilt every line as **goods + freight + insurance** and re-ran the same benchmark (item median, same year) on landed cost per pack.

Freight and insurance add **$72.6M, 4.5% of goods value**. The source file records freight four ways, and each needs its own rule:

| Freight entry | Lines | How it's handled |
|---|---|---|
| A number | 6,198 | Used as is |
| "See ASN-… (ID#:n)" | 2,340 | The shipment's freight sits on line n. It's shared across every line in that shipment by line value ($10.3M) |
| "Freight Included in Commodity Cost" | 1,442 | Zero extra. Most of these (1,123) are DDP lines, which fits the terms |
| "Invoiced Separately", or a pointer to such a line | 344 | Estimated at the freight rate of lines with the same shipment mode and terms. This is $1.4M, 1.9% of all freight |

Insurance is a number on 97% of lines; the rest use that year's median rate.

![Price index vs landed index](charts/06_landed_vs_price_index.png)

**No supplier changes tier.** The five "Fix price" vendors are still above 1.05 on landed cost, and they still account for $11.1M of excess.

- AbbVie drops from 1.31 to 1.25 and S. Buys from 1.50 to 1.38, because the benchmark now includes the freight paid on top for other suppliers' lines.
- Roche gets worse, going from 1.20 to 1.27. It sells FCA, so the buyer pays its freight.
- Strides goes from 1.02 to 0.99 and Orgenics from 1.02 to 1.00. Both look cheaper on a delivered basis.

Some DDP and CIP lines also carry a freight number, which could be the supplier's cost passed through. Re-running with freight set to zero on every seller-paid term gives $37.4M, and again no tier changes.

**Why I retired the same-terms benchmark.** It came out $10.9M below the plain item benchmark, and the README used to put that down to freight. Splitting the gap by cause ([`outputs/same_terms_gap.csv`](outputs/same_terms_gap.csv)) shows most of it is built into the method:

| Cause of the gap | Gap | Share |
|---|---|---|
| Only one supplier bought on those terms, so its own price became the benchmark | $5.4M | 49% |
| Under 5 purchases on those terms, so there's no benchmark and the line counts as zero | $3.6M | 33% |
| Two or more suppliers on the same terms (a fair comparison) | $1.9M | 17% |

Landed cost handles delivery terms directly, by adding the freight each line actually carried. Vendor detail is in [`outputs/landed_cost_by_vendor.csv`](outputs/landed_cost_by_vendor.csv).

---

## Re-awarding volume

The excess says how much was paid above the median. The award question is different: if each item's volume had gone to the cheapest vendor that also delivers on time, what would it have cost? I ran this on landed cost per pack, at the prices each vendor actually charged.

**Where the $38M can move.** Volume can only be re-awarded when another direct vendor was supplying the same item that year ([`outputs/award_excess_split.csv`](outputs/award_excess_split.csv)):

| Where the landed excess sits | Excess | Share |
|---|---|---|
| Lines shipped from regional warehouses (internal transfers, no vendor to switch) | $16.7M | 44% |
| Direct, item bought from 2+ vendors that year | $15.6M | 41% |
| Direct, only one vendor that year | $5.7M | 15% |

That leaves 199 item-years (76 items, $404M landed) in scope.

**The rule** (`sql/07_award_scenario.sql`, `src/award.py`), for each item and year:
- A vendor can receive extra volume if it was on time on 95%+ of its direct lines (20+ lines of record, the scorecard bar) and has 2+ lines of that item behind its price.
- It can grow to 60% of the item's volume at most, so a second source stays in place, and to no more than double what it already supplied. A vendor already above 60% isn't cut back to it.
- Volume fills from the cheapest price up, each vendor to its cap. Every other vendor can keep up to what it had and can't grow. This gives the lowest-cost split within the caps (checked against a linear programming solver).

I ran it two ways. **Same-year** picks vendors on that year's prices and delivery record, which is hindsight and so the most the rule could have saved. **Last year's prices** picks on the previous year's price and the delivery record up to then, and pays this year's actual prices. Spend with vendors that had no price last year (19% of it) stays where it was.

![Award scenario](charts/07_award_scenario.png)

| Caps | Same-year prices | Last year's prices |
|---|---|---|
| 60% share, 2x growth (base) | **$5.0M** (1.2% of $404M) | **$0.5M** (0.1%) |
| 60% share, no growth cap | $8.5M | $2.8M |
| No share cap, 2x growth | $7.1M | $1.0M |
| No caps | $13.8M | $4.8M |

- **Same-year, base caps:** 7% of the spend moves, in 85 of the 199 item-years. Hetero gains $9.3M of spend, Mylan $2.6M and Emcure $1.5M. Aurobindo loses $12.3M, and S. Buys, Cipla and AbbVie lose $1.4–2.3M each. Efavirenz 600mg is 47% of the saving; its 2009 buy alone saves $1.3M (39%) by moving half the volume to Hetero. Volume-weighted on-time rises slightly, from 91.8% to 92.2%.
- 42 item-years ($127M) had no vendor that passed the delivery bar, so nothing moves there. Lowering the bar to 90% changes nothing, because every scored vendor below 95% is also below 87%.
- **Last year's prices:** the saving drops to $0.5M. 35 item-years gain $0.8M and 8 lose $0.3M; the worst is Nevirapine in 2011, -$0.2M after moving volume to Strides. In the 80 item-years where 2+ vendors had a price in both years, last year's cheapest vendor was still the cheapest in 61% of them (67% by value).
- Requiring 1 or 3 lines behind a price instead of 2 gives $5.6M or $3.8M same-year, and about $0.5M on last year's prices.

Re-awarding is worth doing on items like Efavirenz, where a cheaper on-time vendor was already supplying the item. As a savings plan it is smaller than the excess suggests, and it needs current tender quotes because a year-old price list picks the wrong vendor often. Item and vendor detail are in [`outputs/award_by_item.csv`](outputs/award_by_item.csv) and [`outputs/award_by_vendor.csv`](outputs/award_by_vendor.csv), and every cap combination is in [`outputs/award_sensitivity.csv`](outputs/award_sensitivity.csv).

---

## Freight

![Freight by mode](charts/05_freight_by_mode.png)

Air carries 59% of lines, and its freight costs 8.5% of goods value versus 3.2–3.4% for truck and ocean. Per kg it's about 3x ocean. Air was also more often on time (90% vs 83% for ocean), so shifting modes trades cost for reliability. That trade-off is worth testing on non-urgent replenishment orders.

---

## Plan for Every Part

The spend analysis looks back at what was paid. [`pfep/`](pfep/README.md) uses the same purchase lines to plan forward. Every item gets a row with its supplier, measured lead time, usage, pack size, weight, stock rule and order-up-to level ([`pfep/outputs/pfep.csv`](pfep/outputs/pfep.csv)). The policies are set on Sep 2012 to Aug 2014 and replayed on the next 12 months of actual demand.

- **Lead time** from PO to delivery has a median of 109 days and a typical spread of ±68 days. Counting that spread adds 42% to safety stock ($66M to $94M).
- **Fixed safety stock reached 69–78% fill.** One item doubled and was 42% of test-year demand value; without it the lead-time-aware methods reach about 95%.
- **Most demand is booked well ahead.** Quotes go to countries a median of 184 days before delivery, so 94% of demand 3 months out is already known.
- **MRP on booked orders reached 99% fill** on $111M of average stock. Re-planning monthly on a 6-month average reached 92% on $132M. Booked quantities are final delivered quantities, so 99% is an upper bound.

![Service vs stock](pfep/charts/02_service_vs_stock.png)

---

## Definitions & limits

- **Spend** = line item value (goods only, excluding freight and insurance). **Landed cost** = goods + freight + insurance.
- **On time** = delivered on or before the scheduled delivery date.
- **Direct vs. warehouse:** 52% of lines ship from regional warehouses. Those are internal transfers with no external vendor, so the scorecard covers direct purchases only. Warehouse lines were on time 83% of the time versus 95% for direct, which is worth its own look.
- Freight is a number on 60% of lines. The rest say "included in commodity cost", "invoiced separately" or point to another shipment. The freight-by-mode figures use numeric lines only. Landed cost uses the rules in [Landed cost](#landed-cost), and only "invoiced separately" lines are estimated.
- Price differences can also reflect order size, shelf life or urgency, which the data doesn't capture. Treat the excess as a starting point for negotiation.
- The award scenario assumes a vendor keeps its price on up to twice its volume. Vendor capacity, product registration in each country and contract terms aren't in the data.

---

## How to run

```bash
pip install -r requirements.txt
python run_all.py          # spend analysis and supplier scorecard
python pfep/run_all.py     # Plan for Every Part and MRP replay
```

The source file is included in `data/raw/` (public US government data, [source](data/README.md)). A full run takes a few seconds; console output is in [`outputs/run_log.txt`](outputs/run_log.txt).

```
sql/
  01_quality_checks.sql      duplicates, value = qty x price, text in numeric fields
  02_clean_lines.sql         parsed dates, numeric freight, on-time flag, lead time
  03_spend.sql               spend by year and channel, vendor pareto
  04_price_variance.sql      item-year median benchmarks, excess per line and per item
  05_vendor_scorecard.sql    price index, on-time, lead time, freight per vendor; freight by mode
  06_landed_cost.sql         freight and insurance per line, landed benchmark, landed index per vendor
  07_award_scenario.sql      landed price per item, year and vendor; delivery record to date and last year's price
src/
  data.py                    loads the CSV into DuckDB, runs the SQL
  scorecard.py               tier rules
  landed.py                  landed vs price index, benchmark comparison, same-terms gap
  award.py                   award / consolidation scenario, caps, sensitivity
  charts.py
outputs/
  summary.csv  supplier_scorecard.csv  scorecard_tiers.csv  item_opportunity.csv
  vendor_pareto.csv  spend_by_year.csv  freight_by_mode.csv  price_variance_by_line.csv
  landed_cost_by_vendor.csv  benchmark_comparison.csv  same_terms_gap.csv
  award_summary.csv  award_excess_split.csv  award_by_item.csv  award_by_vendor.csv
  award_sensitivity.csv  award_forward_by_year.csv
pfep/                        Plan for Every Part and MRP (own SQL, src, outputs, charts; see pfep/README.md)
```
