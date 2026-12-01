-- Award / consolidation scenario: one row per item, year and direct vendor.
-- Prices are landed cost per pack (goods + freight + insurance), so vendors on different
-- delivery terms compare fairly. Only item-years bought from 2+ direct vendors can move volume.
--
-- Two views of each vendor's delivery record:
--   full history  -> same on-time rate the scorecard uses (20+ direct lines)
--   prior years   -> direct lines scheduled before this year only, so a forward-looking award
--                    uses only what was known when it was made
-- prev_* columns hold the same vendor's landed price for the item in the year before.

CREATE OR REPLACE TABLE award_base AS
WITH d AS (
    SELECT * FROM landed_lines
    WHERE channel = 'Direct from vendor' AND packs > 0 AND pack_price > 0
),
viy AS (
    SELECT item, year, vendor,
           COUNT(*)                        AS lines,
           SUM(packs)                      AS packs,
           SUM(line_value)                 AS goods_usd,
           SUM(landed_value)               AS landed_usd,
           SUM(landed_value) / SUM(packs)  AS landed_per_pack
    FROM d GROUP BY item, year, vendor
),
iy AS (
    SELECT item, year, COUNT(*) AS vendors, SUM(packs) AS item_packs
    FROM viy GROUP BY item, year
    HAVING COUNT(*) >= 2
),
vendor_year AS (
    SELECT vendor, year, COUNT(*) AS n, SUM(on_time::INT) AS n_on_time
    FROM lines WHERE channel = 'Direct from vendor'
    GROUP BY vendor, year
),
vendor_prior AS (
    SELECT vendor, year,
           SUM(n) OVER w         AS prior_lines,
           SUM(n_on_time) OVER w AS prior_on_time
    FROM vendor_year
    WINDOW w AS (PARTITION BY vendor ORDER BY year ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING)
),
vendor_all AS (
    SELECT vendor, COUNT(*) AS all_lines, AVG(on_time::INT) AS on_time_all
    FROM lines WHERE channel = 'Direct from vendor'
    GROUP BY vendor
)
SELECT
    v.item, v.year, v.vendor, v.lines, v.packs, v.goods_usd, v.landed_usd, v.landed_per_pack,
    i.vendors, i.item_packs,
    a.all_lines, a.on_time_all,
    COALESCE(p.prior_lines, 0)                               AS prior_lines,
    p.prior_on_time / NULLIF(p.prior_lines, 0)               AS on_time_prior,
    pv.lines                                                 AS prev_lines,
    pv.landed_per_pack                                       AS prev_landed_per_pack
FROM viy v
JOIN iy i            USING (item, year)
JOIN vendor_all a    USING (vendor)
LEFT JOIN vendor_prior p USING (vendor, year)
LEFT JOIN viy pv     ON pv.item = v.item AND pv.vendor = v.vendor AND pv.year = v.year - 1
ORDER BY v.item, v.year, v.landed_per_pack;
