-- The first version of this analysis, kept to show what went wrong. It puts all
-- towns together, so old flats in central towns make short leases look dear.
SELECT
    d.year,
    (f.remaining_lease_years / 10) * 10 AS lease_decade,
    count(*)                            AS sales,
    round(avg(f.price_per_sqm))         AS average_price_per_sqm
FROM hdb_live.fact_resale f
JOIN hdb_live.dim_date d USING (date_key)
JOIN hdb_live.dim_flat_type ft USING (flat_type_key)
WHERE ft.flat_type = '4 ROOM'
  AND d.year IN (2010, 2016, 2019, 2022, 2025)
GROUP BY d.year, lease_decade
HAVING count(*) >= 100
ORDER BY d.year, lease_decade;
