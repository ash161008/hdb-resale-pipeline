-- Hide one sale in five, estimate each building's lease start from the other
-- four, then see how far off the hidden sales are.
WITH sales AS (
    SELECT f.resale_id, f.building_key, c.implied_lease_start, c.published_lease_months,
           f.remaining_lease_years,
           f.resale_id % 5 = 0 AS hidden
    FROM hdb_live.fact_resale f
    JOIN hdb_live.clean_resale c USING (resale_id)
    WHERE c.implied_lease_start IS NOT NULL
),
estimates AS (
    -- The same rule that fills dim_building.estimated_lease_start.
    SELECT building_key, mode() WITHIN GROUP (ORDER BY implied_lease_start) AS lease_start
    FROM sales
    WHERE NOT hidden
    GROUP BY building_key
)
SELECT
    s.resale_id,
    ((extract(year FROM s.implied_lease_start) - extract(year FROM e.lease_start)) * 12
      + extract(month FROM s.implied_lease_start) - extract(month FROM e.lease_start))::int
        AS months_off,
    -- For comparison: how far off our main whole-year lease figure is.
    s.remaining_lease_years * 12 - s.published_lease_months AS whole_year_months_off
FROM sales s
-- A hidden sale with no other sale in its building has no estimate to test.
LEFT JOIN estimates e USING (building_key)
WHERE s.hidden;
