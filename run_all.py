"""Run the full analysis: SQL spend cube -> price variance -> supplier scorecard -> landed cost -> charts
-> award / consolidation scenario."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import pandas as pd  # noqa: E402

import award  # noqa: E402
import charts  # noqa: E402
import data  # noqa: E402
import landed  # noqa: E402
import scorecard  # noqa: E402
from config import CHART_DIR, OUT_DIR  # noqa: E402

pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)


def main():
    OUT_DIR.mkdir(exist_ok=True)
    CHART_DIR.mkdir(exist_ok=True)

    t = data.build()
    lines, pv, items = t["lines"], t["price_variance"], t["item_opportunity"]
    card = scorecard.tiers(t["vendor_scorecard"])
    tiers = scorecard.tier_summary(card)

    print("\nVendor concentration (direct)\n", t["vendor_pareto"].head(10).round(3).to_string(index=False))
    print("\nTop items by price variance\n", items.head(10).round(3).to_string(index=False))
    print("\nSupplier scorecard\n", card.round(3).to_string(index=False))
    print("\nTiers\n", tiers.round(3).to_string(index=False))
    print("\nFreight by shipment mode\n", t["freight_by_mode"].round(3).to_string(index=False))

    ll, lv = t["landed_lines"], t["landed_variance"]
    items = items.merge(lv.groupby("item").landed_excess_usd.sum().reset_index(), on="item", how="left")
    vl = landed.vendor_table(card, t["vendor_landed"])
    bench = landed.benchmarks(pv, lv)
    gap = landed.same_terms_gap(pv)
    print("\nFreight source (all lines)\n", ll.groupby("freight_source")
          .agg(lines=("line_id", "size"), goods_usd=("line_value", "sum"), freight_usd=("freight_usd", "sum"))
          .round(0).reset_index().to_string(index=False))
    print("\nBenchmarks compared\n", bench.round(4).to_string(index=False))
    print("\nWhy the same-terms benchmark is lower\n", gap.round(3).to_string(index=False))
    print("\nPrice index vs landed index\n", vl.round(3).to_string(index=False))

    direct = lines[lines.channel == "Direct from vendor"]
    top3 = card.head(3)
    summary = {
        "lines": len(lines),
        "total_spend_usd": lines.line_value.sum(),
        "years": f"{lines.year.min()}-{lines.year.max()}",
        "direct_spend_usd": direct.line_value.sum(),
        "direct_vendors": direct.vendor.nunique(),
        "top5_vendor_share_of_direct": t["vendor_pareto"].cumulative_share.iloc[4],
        "benchmarked_spend_usd": pv.line_value.sum(),
        "benchmarked_share_of_spend": pv.line_value.sum() / lines.line_value.sum(),
        "excess_vs_item_median_usd": pv.excess_usd.sum(),
        "excess_vs_item_median_pct": pv.excess_usd.sum() / pv.line_value.sum(),
        "excess_same_terms_usd": pv.excess_usd_same_terms.sum(),
        "excess_same_terms_pct": pv.excess_usd_same_terms.sum() / pv.line_value.sum(),
        "scorecard_vendors": len(card),
        "scorecard_share_of_direct_spend": card.spend.sum() / direct.line_value.sum(),
        "top3_vendors_share_of_direct": top3.spend.sum() / direct.line_value.sum(),
        "top3_vendors_on_time_min": top3.on_time_rate.min(),
        "top3_vendors_on_time_max": top3.on_time_rate.max(),
        "direct_on_time_rate": direct.on_time.mean(),
        "warehouse_on_time_rate": lines[lines.channel != "Direct from vendor"].on_time.mean(),
        "freight_usd": ll.freight_usd.sum(),
        "insurance_usd": ll.insurance_usd.sum(),
        "freight_insurance_pct_of_goods": (ll.freight_usd.sum() + ll.insurance_usd.sum()) / ll.line_value.sum(),
        "freight_estimated_share": ll.loc[ll.freight_estimated, "freight_usd"].sum() / ll.freight_usd.sum(),
        "excess_landed_usd": lv.landed_excess_usd.sum(),
        "excess_landed_pct": lv.landed_excess_usd.sum() / lv.landed_value.sum(),
        "excess_landed_seller_terms_no_freight_usd": lv.landed_excess_usd_term_rule.sum(),
        "scorecard_vendors_changing_tier_on_landed_cost": int((vl.tier != vl.landed_tier).sum()),
        "fix_price_excess_landed_usd": vl.loc[vl.landed_tier == "Fix price", "landed_excess_usd"].sum(),
    }
    print("\nSummary\n", pd.Series(summary).to_string())

    for name in ["spend_by_year", "vendor_pareto", "item_opportunity", "freight_by_mode"]:
        t[name].to_csv(OUT_DIR / f"{name}.csv", index=False)
    card.to_csv(OUT_DIR / "supplier_scorecard.csv", index=False)
    tiers.to_csv(OUT_DIR / "scorecard_tiers.csv", index=False)
    pv.to_csv(OUT_DIR / "price_variance_by_line.csv", index=False)
    pd.Series(summary).to_csv(OUT_DIR / "summary.csv", header=["value"])
    vl.to_csv(OUT_DIR / "landed_cost_by_vendor.csv", index=False)
    bench.to_csv(OUT_DIR / "benchmark_comparison.csv", index=False)
    gap.to_csv(OUT_DIR / "same_terms_gap.csv", index=False)

    charts.make_all(t, card, items, vl)

    # Award / consolidation scenario (direct item-years with 2+ vendors, landed cost)
    base = t["award_base"]
    split = award.excess_split(lv, base)
    runs = {m: award.run(base, m) for m in ["hindsight", "forward"]}
    sens = award.sensitivity(base)
    by_item = pd.concat([award.item_table(a).assign(mode=m) for m, a in runs.items()])
    by_vendor = pd.concat([award.vendor_table(a, card).assign(mode=m) for m, a in runs.items()])
    by_year = award.forward_by_year(runs["forward"])
    award_summary = {f"{m}_{k}": v for m, a in runs.items() for k, v in award.totals(a).items()}
    award_summary.update({f"price_rank_{k}": v for k, v in award.price_rank_holds(base).items()})
    scope_excess = split.loc[split["where"].str.startswith("Direct, item bought"), "landed_excess_usd"].sum()
    award_summary["landed_excess_in_award_scope_usd"] = scope_excess
    print("\nWhere the landed excess sits\n", split.round(3).to_string(index=False))
    print("\nAward scenario (60% share cap, 2x growth cap)\n", pd.Series(award_summary).to_string(float_format=lambda v: f"{v:,.4f}"))
    print("\nAward sensitivity\n", sens[["mode", "share_cap", "growth_cap", "min_price_lines", "on_time_min",
                                          "saving_usd", "saving_pct", "volume_moved_pct"]]
          .to_string(index=False, float_format=lambda v: f"{v:,.4f}"))
    print("\nForward award, saving by year\n", by_year.to_string(index=False, float_format=lambda v: f"{v:,.4f}"))
    print("\nVendor volume shift, same-year prices\n",
          by_vendor[(by_vendor["mode"] == "hindsight") & (by_vendor.change_usd.abs() > 1e5)]
          [["vendor", "tier", "landed_usd", "new_landed_usd", "change_usd", "change_pct"]]
          .to_string(index=False, float_format=lambda v: f"{v:,.3f}"))
    split.to_csv(OUT_DIR / "award_excess_split.csv", index=False)
    by_item.to_csv(OUT_DIR / "award_by_item.csv", index=False)
    by_vendor.to_csv(OUT_DIR / "award_by_vendor.csv", index=False)
    sens.to_csv(OUT_DIR / "award_sensitivity.csv", index=False)
    by_year.to_csv(OUT_DIR / "award_forward_by_year.csv", index=False)
    pd.Series(award_summary).to_csv(OUT_DIR / "award_summary.csv", header=["value"])
    charts.award_scenario(sens, by_vendor[by_vendor["mode"] == "hindsight"], scope_excess)
    print("\nOutputs written to outputs and charts")


if __name__ == "__main__":
    main()
