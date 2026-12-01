"""Static charts for the README."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mtick  # noqa: E402

from config import CHART_DIR  # noqa: E402
from scorecard import ON_TIME_TARGET, PRICE_LIMIT, short_name  # noqa: E402

INK, MUTED, ACCENT, LIGHT = "#1f2328", "#656d76", "#1f6feb", "#afb8c1"
TIER_COLORS = {"Preferred": "#2da44e", "Fix delivery": "#bf8700", "Fix price": "#cf222e",
               "Review: price and delivery": "#8250df"}

plt.rcParams.update({
    "figure.dpi": 150, "font.size": 10, "axes.edgecolor": "#d0d7de", "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
    "axes.grid": True, "grid.color": "#eaeef2", "grid.linewidth": 0.8, "legend.frameon": False,
})


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(CHART_DIR / name, bbox_inches="tight")
    plt.close(fig)


def spend_by_year(sby):
    p = sby.pivot(index="year", columns="channel", values="spend").fillna(0) / 1e6
    fig, ax = plt.subplots(figsize=(8, 3))
    bottom = 0
    for col, color in [("Direct from vendor", ACCENT), ("From regional warehouse", LIGHT)]:
        ax.bar(p.index, p[col], bottom=bottom, color=color, label=col)
        bottom = bottom + p[col]
    ax.set_title("Spend by year and channel")
    ax.set_ylabel("$ millions")
    ax.set_xticks(p.index)
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    _save(fig, "01_spend_by_year.png")


def pareto(vp):
    top = vp.head(15)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.bar(range(len(top)), top.spend / 1e6, color=ACCENT)
    ax.set_xticks(range(len(top)))
    ax.set_xticklabels([short_name(v) for v in top.vendor], rotation=55, ha="right", fontsize=8.5)
    ax.set_ylabel("Direct spend, $ millions")
    ax.grid(axis="x", visible=False)
    ax2 = ax.twinx()
    ax2.plot(range(len(top)), top.cumulative_share * 100, color=INK, marker="o", ms=3.5, lw=1.4)
    ax2.set_ylim(0, 105)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.grid(False)
    ax2.spines["right"].set_visible(True)
    ax.set_title("Direct spend is concentrated: top 5 vendors = "
                 f"{vp.cumulative_share.iloc[4]:.0%} of it")
    _save(fig, "02_vendor_pareto.png")


def quadrant(card):
    c = card.dropna(subset=["price_index"])
    fig, ax = plt.subplots(figsize=(8.5, 5.2))
    x_cap = 1.6
    for tier, g in c.groupby("tier"):
        ax.scatter(g.price_index.clip(upper=x_cap), g.on_time_rate * 100, s=g.spend / 6e5 + 15,
                   color=TIER_COLORS[tier], alpha=0.75, edgecolor="white", lw=0.8, label=tier)
    label = c[(c.spend > 2e7) | ((c.tier != "Preferred") & (c.spend > 5e6))]
    for _, r in label.iterrows():
        dy = -11 if r.vendor.startswith("HETERO") else -3
        ax.annotate(short_name(r.vendor), (min(r.price_index, x_cap), r.on_time_rate * 100),
                    xytext=(6, dy), textcoords="offset points", fontsize=8.5, color=INK)
    for _, r in c[c.price_index > x_cap].iterrows():
        ax.annotate(f"{short_name(r.vendor)} ({r.price_index:.2f}x)", (x_cap, r.on_time_rate * 100),
                    xytext=(-8, 6), textcoords="offset points", fontsize=8, color=MUTED, ha="right")
    ax.axvline(PRICE_LIMIT, color=MUTED, ls=":", lw=1)
    ax.axhline(ON_TIME_TARGET * 100, color=MUTED, ls=":", lw=1)
    ax.set_xlabel("Price index (1.00 = item median price that year; lower is cheaper)")
    ax.set_ylabel("Lines delivered on time")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax.set_title("Supplier scorecard: price vs. delivery (bubble = spend)")
    ax.legend(loc="lower right", markerscale=0.6, fontsize=8.5)
    _save(fig, "03_supplier_scorecard.png")


def item_excess(items):
    top = items.head(10)[::-1]
    fig, ax = plt.subplots(figsize=(9, 4))
    y = range(len(top))
    ax.barh([i + 0.2 for i in y], top.excess_usd / 1e6, height=0.4, color=ACCENT, label="vs. item median price")
    ax.barh([i - 0.2 for i in y], top.landed_excess_usd / 1e6, height=0.4, color=LIGHT,
            label="vs. item median landed cost (+ freight, insurance)")
    ax.set_yticks(list(y))
    ax.set_yticklabels([(", ".join(t.split(", ")[:2]) if t.startswith("HIV") else t.split(", ")[0])[:52]
                        for t in top.item], fontsize=8.5)
    ax.set_xlabel("$ millions paid above benchmark")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right", fontsize=8.5)
    ax.set_title("Where price variance sits: top 10 items")
    _save(fig, "04_price_variance_items.png")


def freight(fm):
    f = fm.dropna(subset=["shipment_mode"]).set_index("shipment_mode").loc[["Air", "Air Charter", "Ocean", "Truck"]]
    fig, axes = plt.subplots(1, 2, figsize=(9, 2.8))
    for ax, col, title, fmt in [
        (axes[0], "freight_pct_of_value", "Freight as % of goods value", lambda v: f"{v:.1%}"),
        (axes[1], "freight_usd_per_kg", "Freight $ per kg", lambda v: f"${v:.2f}"),
    ]:
        bars = ax.barh(f.index, f[col], color=[ACCENT if m == "Air" else LIGHT for m in f.index])
        ax.bar_label(bars, labels=[fmt(v) for v in f[col]], padding=3, fontsize=9, color=INK)
        ax.invert_yaxis()
        ax.set_title(title, fontsize=10.5)
        ax.grid(axis="y", visible=False)
        ax.set_xticks([])
        ax.set_xlim(0, f[col].max() * 1.3)
    _save(fig, "05_freight_by_mode.png")


def landed_vs_price(vl):
    v = vl.dropna(subset=["price_index", "landed_index"]).sort_values("spend").reset_index(drop=True)
    x_cap = 1.6
    fig, ax = plt.subplots(figsize=(8.5, 6.2))
    for i, r in v.iterrows():
        p, l = min(r.price_index, x_cap), min(r.landed_index, x_cap)
        color = TIER_COLORS[r.landed_tier]
        ax.plot([p, l], [i, i], color=LIGHT, lw=2, zorder=1)
        ax.scatter(p, i, s=28, facecolor="white", edgecolor=color, lw=1.4, zorder=2)
        ax.scatter(l, i, s=34, color=color, zorder=3)
        if r.price_index > x_cap:
            ax.annotate(f"off scale: {r.price_index:.2f} \u2192 {r.landed_index:.2f}", (x_cap, i), xytext=(-10, -3),
                        textcoords="offset points", fontsize=7.5, color=MUTED, ha="right")
    ax.set_yticks(range(len(v)))
    ax.set_yticklabels([f"{short_name(n)[:30]} ({t})" for n, t in zip(v.vendor, v.main_inco_term)], fontsize=8)
    ax.axvline(1.0, color=LIGHT, lw=1)
    ax.axvline(PRICE_LIMIT, color=MUTED, ls=":", lw=1)
    ax.text(PRICE_LIMIT + 0.005, len(v) - 0.4, "fix-price line (1.05)", fontsize=7.5, color=MUTED)
    ax.set_xlim(0.83, x_cap + 0.02)
    ax.set_xlabel("Index vs. item median that year (open = goods price only, filled = landed cost)")
    ax.grid(axis="y", visible=False)
    for tier in ["Preferred", "Fix delivery", "Fix price"]:
        ax.scatter([], [], color=TIER_COLORS[tier], s=30, label=tier)
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Adding freight and insurance moves no supplier across the price line")
    _save(fig, "06_landed_vs_price_index.png")


def make_all(t, card, items, vl):
    spend_by_year(t["spend_by_year"])
    pareto(t["vendor_pareto"])
    quadrant(card)
    item_excess(items)
    freight(t["freight_by_mode"])
    landed_vs_price(vl)


def award_scenario(sens, vendors, scope_excess):
    """Left: saving from re-awarding volume under each rule. Right: who gains and loses volume."""
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1, 1.15]})

    pick = [("hindsight", 0.6, 2.0, "Same-year prices, caps on"), ("hindsight", 1.0, float("inf"), "Same-year prices, no caps"),
            ("forward", 0.6, 2.0, "Last year's prices, caps on"), ("forward", 1.0, float("inf"), "Last year's prices, no caps")]
    s = sens[sens.min_price_lines.eq(2) & sens.on_time_min.eq(0.95)]
    vals = [s[(s["mode"] == m) & (s.share_cap == sc) & (s.growth_cap == g)].saving_usd.iloc[0] / 1e6 for m, sc, g, _ in pick]
    colors = [ACCENT, LIGHT, ACCENT, LIGHT]
    y = list(range(len(pick)))[::-1]
    ax.barh(y, vals, color=colors, height=0.6)
    ax.set_axisbelow(True)
    for yi, v in zip(y, vals):
        inside = v > 0.75 * scope_excess / 1e6
        ax.text(v - 0.25 if inside else v + 0.25, yi, f"${v:.1f}M", va="center", ha="right" if inside else "left",
                fontsize=9, color="white" if inside else INK)
    ax.axvline(scope_excess / 1e6, color=MUTED, ls="--", lw=1)
    ax.text(scope_excess / 1e6, len(pick) - 0.45, f"excess in these items ${scope_excess / 1e6:.1f}M ",
            ha="right", va="bottom", fontsize=8.5, color=MUTED)
    ax.set_yticks(y)
    ax.set_yticklabels([p[3] for p in pick], fontsize=9)
    ax.set_xlim(0, scope_excess / 1e6 * 1.12)
    ax.set_ylim(-0.6, len(pick) - 0.1)
    ax.set_xlabel("Saving on landed cost, $ millions")
    ax.set_title("Saving from moving volume to the\ncheapest vendor that is 95%+ on time")
    ax.grid(axis="y", visible=False)

    v = vendors[vendors.change_usd.abs() > 0.5e6].sort_values("change_usd")
    yv = range(len(v))
    bx.barh(yv, v.change_usd / 1e6, color=[TIER_COLORS.get(t, LIGHT) for t in v.tier], height=0.6)
    bx.set_axisbelow(True)
    bx.axvline(0, color=MUTED, lw=0.8)
    bx.set_yticks(list(yv))
    bx.set_yticklabels([short_name(n) for n in v.vendor], fontsize=9)
    bx.set_xlabel("Change in landed spend, $ millions (same-year prices, caps on)")
    gainers = ", ".join(short_name(n).split()[0].title() for n in v[v.change_usd > 0].sort_values("change_usd", ascending=False).vendor.head(3))
    bx.set_title(f"Volume moves from the late and the\nexpensive to {gainers}")
    bx.grid(axis="y", visible=False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=TIER_COLORS[t]) for t in ["Preferred", "Fix delivery", "Fix price"]]
    bx.legend(handles, ["Preferred", "Fix delivery", "Fix price"], loc="lower right", fontsize=8.5, title="Scorecard tier",
              title_fontsize=8.5)
    _save(fig, "07_award_scenario.png")
