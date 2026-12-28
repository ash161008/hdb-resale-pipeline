-- The one query behind every regression, so they all use the same sales.
SELECT
    t.town,
    d.sale_month,
    f.price_per_sqm::float8  AS price_per_sqm,
    f.floor_area_sqm::float8 AS floor_area_sqm,
    f.remaining_lease_years,
    s.storey_range,
    fm.flat_model,
    f.building_key
FROM hdb_live.fact_resale f
JOIN hdb_live.dim_date d USING (date_key)
JOIN hdb_live.dim_town t USING (town_key)
JOIN hdb_live.dim_flat_type ft USING (flat_type_key)
JOIN hdb_live.dim_flat_model fm USING (flat_model_key)
JOIN hdb_live.dim_storey s USING (storey_key)
WHERE ft.flat_type = '4 ROOM'
  AND d.sale_month BETWEEN %(first_month)s AND %(last_month)s
ORDER BY t.town, f.resale_id;
