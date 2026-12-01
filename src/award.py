"""Award / consolidation scenario: move each multi-vendor item's volume toward its cheapest
reliable vendor, within caps, and price the result at the landed cost vendors actually charged.

Per item and year (direct purchases, 2+ vendors), with Q = the packs bought that year:
  eligible vendor = on time on >= 95% of its direct lines (20+ lines of record) and 2+ lines
                    of this item behind its price
  cap             = an eligible vendor can grow to min(share cap x Q, growth cap x its own packs),
                    or keeps its current volume if that is already higher.
                    Any other vendor keeps at most what it had.
  allocation      = fill the volume from the cheapest decision price up, each vendor to its cap.
                    With one item and linear prices this greedy fill is the lowest-cost answer
                    (it matches scipy's linprog on every item-year).
  saving          = actual landed cost - landed cost of the new split at each vendor's actual price

Two ways of deciding:
  hindsight - prices and delivery record from the same year (the most this rule could have saved)
  forward   - decided on last year's price and the delivery record up to last year, then paid
              at this year's prices. Volume of vendors with no price last year stays where it was.
"""
import numpy as np
import pandas as pd

ON_TIME_MIN = 0.95
MIN_RECORD_LINES = 20   # same bar as the supplier scorecard
MIN_PRICE_LINES = 2     # lines of the item behind a vendor's price before it can receive volume
SHARE_CAP = 0.60        # no vendor above 60% of an item's volume (keeps a second source)
GROWTH_CAP = 2.0        # no vendor more than doubles what it supplied of that item that year

SHARE_CAPS = [0.5, 0.6, 0.8, 1.0]
GROWTH_CAPS = [1.5, 2.0, 3.0, np.inf]


def _frame(base, mode, on_time_min=ON_TIME_MIN, min_price_lines=MIN_PRICE_LINES):
    b = base.copy()
    if mode == "hindsight":
        b["decision_price"] = b.landed_per_pack
        b["eligible"] = ((b.all_lines >= MIN_RECORD_LINES) & (b.on_time_all >= on_time_min)
                         & (b.lines >= min_price_lines))
    elif mode == "forward":
        b["decision_price"] = b.prev_landed_per_pack
        b["eligible"] = ((b.prior_lines >= MIN_RECORD_LINES) & (b.on_time_prior >= on_time_min)
                         & (b.prev_lines >= min_price_lines))
    else:
        raise ValueError(mode)
    b["eligible"] = b.eligible.fillna(False).astype(bool)
    return b


def _allocate(g, share_cap, growth_cap):
    q_total = g.packs.sum()
    fixed = g.decision_price.isna()
    new = g.packs.where(fixed, 0.0).astype(float)
    cap = np.where(g.eligible,
                   np.maximum(g.packs, np.minimum(share_cap * q_total, growth_cap * g.packs)),
                   g.packs)
    left = q_total - new.sum()
    for i in g.loc[~fixed].sort_values(["decision_price", "landed_per_pack", "vendor"]).index:
        take = min(cap[g.index.get_loc(i)], left)
        new[i] = take
        left -= take
    if left > 1e-6:
        raise RuntimeError(f"unallocated volume for {g.item.iloc[0]} {g.year.iloc[0]}")
    return new


def run(base, mode="hindsight", share_cap=SHARE_CAP, growth_cap=GROWTH_CAP,
        on_time_min=ON_TIME_MIN, min_price_lines=MIN_PRICE_LINES):
    """Vendor-level allocation for every multi-vendor item-year."""
    b = _frame(base, mode, on_time_min, min_price_lines)
    b["new_packs"] = np.nan
    for _, g in b.groupby(["item", "year"], sort=False):
        b.loc[g.index, "new_packs"] = _allocate(g, share_cap, growth_cap)
    b["new_landed_usd"] = b.new_packs * b.landed_per_pack
    b["moved_packs"] = b.new_packs - b.packs
    return b


def item_table(alloc):
    g = alloc.groupby(["item", "year"])
    t = g.agg(vendors=("vendor", "size"), packs=("packs", "sum"),
              landed_usd=("landed_usd", "sum"), new_landed_usd=("new_landed_usd", "sum"),
              eligible_vendors=("eligible", "sum")).reset_index()
    t["saving_usd"] = t.landed_usd - t.new_landed_usd
    t["saving_pct"] = t.saving_usd / t.landed_usd
    gain = alloc[alloc.moved_packs > 1e-9]
    top = (gain.sort_values("moved_packs", ascending=False)
           .drop_duplicates(["item", "year"])[["item", "year", "vendor"]]
           .rename(columns={"vendor": "main_receiving_vendor"}))
    t = t.merge(top, on=["item", "year"], how="left")
    t["packs_moved"] = g.apply(lambda x: x.moved_packs.clip(lower=0).sum(), include_groups=False).values
    t["share_moved"] = t.packs_moved / t.packs
    return t.sort_values("saving_usd", ascending=False)


def vendor_table(alloc, card):
    v = alloc.groupby("vendor").agg(
        item_years=("item", "size"), landed_usd=("landed_usd", "sum"),
        new_landed_usd=("new_landed_usd", "sum"), on_time_all=("on_time_all", "first"),
        all_lines=("all_lines", "first")).reset_index()
    v["change_usd"] = v.new_landed_usd - v.landed_usd
    v["change_pct"] = v.change_usd / v.landed_usd
    v = v.merge(card[["vendor", "tier", "price_index"]], on="vendor", how="left")
    v["tier"] = v.tier.fillna("Not scored (under 20 lines)")
    return v.sort_values("change_usd")


def totals(alloc):
    """Headline numbers for one allocation, incl. volume-weighted on-time before and after."""
    a = alloc
    saving = a.landed_usd.sum() - a.new_landed_usd.sum()
    w_before = (a.landed_usd * a.on_time_all).sum() / a.landed_usd.sum()
    w_after = (a.new_landed_usd * a.on_time_all).sum() / a.new_landed_usd.sum()
    moved_usd = (a.moved_packs.clip(lower=0) * a.landed_per_pack).sum()
    return {
        "item_years": a.groupby(["item", "year"]).ngroups,
        "items": a.item.nunique(),
        "landed_in_scope_usd": a.landed_usd.sum(),
        "saving_usd": saving,
        "saving_pct": saving / a.landed_usd.sum(),
        "volume_moved_usd": moved_usd,
        "volume_moved_pct": moved_usd / a.new_landed_usd.sum(),
        "item_years_with_saving": int((a.groupby(["item", "year"])
                                       .apply(lambda x: (x.landed_usd - x.new_landed_usd).sum(),
                                              include_groups=False) > 1).sum()),
        "on_time_weighted_before": w_before,
        "on_time_weighted_after": w_after,
    }


def sensitivity(base):
    rows = []
    for mode in ["hindsight", "forward"]:
        for s in SHARE_CAPS:
            for gcap in GROWTH_CAPS:
                r = totals(run(base, mode, s, gcap))
                rows.append({"mode": mode, "share_cap": s, "growth_cap": gcap, "min_price_lines": MIN_PRICE_LINES,
                             "on_time_min": ON_TIME_MIN, **r})
        for m in [1, 3]:
            r = totals(run(base, mode, min_price_lines=m))
            rows.append({"mode": mode, "share_cap": SHARE_CAP, "growth_cap": GROWTH_CAP, "min_price_lines": m,
                         "on_time_min": ON_TIME_MIN, **r})
        r = totals(run(base, mode, on_time_min=0.90))
        rows.append({"mode": mode, "share_cap": SHARE_CAP, "growth_cap": GROWTH_CAP,
                     "min_price_lines": MIN_PRICE_LINES, "on_time_min": 0.90, **r})
    return pd.DataFrame(rows)


def forward_by_year(alloc):
    a = alloc.assign(saving=alloc.landed_usd - alloc.new_landed_usd)
    y = a.groupby("year").agg(landed_usd=("landed_usd", "sum"), saving_usd=("saving", "sum")).reset_index()
    y["saving_pct"] = y.saving_usd / y.landed_usd
    return y


def excess_split(landed_variance, base):
    """Where the landed excess sits: only direct item-years with 2+ vendors can be re-awarded."""
    multi = base[["item", "year"]].drop_duplicates().assign(multi=True)
    x = landed_variance.merge(multi, on=["item", "year"], how="left")
    x["where"] = np.select(
        [x.channel != "Direct from vendor", x.multi.fillna(False).astype(bool)],
        ["From regional warehouse (no vendor to switch)", "Direct, item bought from 2+ vendors that year"],
        default="Direct, one vendor that year")
    t = x.groupby("where").agg(lines=("line_id", "size"), landed_usd=("landed_value", "sum"),
                               landed_excess_usd=("landed_excess_usd", "sum")).reset_index()
    t["share_of_excess"] = t.landed_excess_usd / t.landed_excess_usd.sum()
    return t.sort_values("landed_excess_usd", ascending=False)


def price_rank_holds(base):
    """Item-years where 2+ vendors have a price this year and last year:
    is last year's cheapest vendor still the cheapest?"""
    x = base[base.prev_landed_per_pack.notna()]
    rows = []
    for (item, year), d in x.groupby(["item", "year"]):
        if len(d) < 2:
            continue
        rows.append({"item": item, "year": year, "landed_usd": d.landed_usd.sum(),
                     "same_cheapest": d.landed_per_pack.idxmin() == d.prev_landed_per_pack.idxmin()})
    r = pd.DataFrame(rows)
    return {"item_years_compared": len(r), "same_cheapest_share": r.same_cheapest.mean(),
            "same_cheapest_share_by_value": (r.same_cheapest * r.landed_usd).sum() / r.landed_usd.sum()}
