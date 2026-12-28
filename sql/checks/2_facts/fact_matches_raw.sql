-- Rebuild every fact from the raw text and list what differs. It reads raw, not
-- clean_resale, so a mistake in the clean step is caught too.
WITH expected AS (
    SELECT
        r.*,
        99 - (left(r.month, 4)::int - coalesce(rule.lease_commence_year, r.lease_commence_date::int))
            AS remaining_lease_years
    FROM raw_resale r
    LEFT JOIN building_rules rule
      ON rule.block = r.block
     AND rule.street_name = r.street_name
     AND (r.month || '-01')::date >= rule.valid_from
     AND (r.month || '-01')::date < rule.valid_to
),
compared AS (
    SELECT
        e.source_file,
        e.source_row,
        concat_ws(', ',
            CASE WHEN f.resale_id IS NULL THEN 'sale missing' END,
            CASE WHEN f.resale_price IS DISTINCT FROM e.resale_price::numeric THEN 'price' END,
            CASE WHEN f.floor_area_sqm IS DISTINCT FROM e.floor_area_sqm::numeric THEN 'area' END,
            CASE WHEN f.price_per_sqm IS DISTINCT FROM e.resale_price::numeric / e.floor_area_sqm::numeric
                 THEN 'price per sqm' END,
            CASE WHEN t.town IS DISTINCT FROM e.town OR b.town IS DISTINCT FROM e.town THEN 'town' END,
            CASE WHEN b.block IS DISTINCT FROM e.block OR b.street_name IS DISTINCT FROM e.street_name
                 THEN 'block' END,
            CASE WHEN ft.flat_type IS DISTINCT FROM replace(e.flat_type, 'MULTI GENERATION', 'MULTI-GENERATION')
                 THEN 'flat type' END,
            CASE WHEN fm.flat_model IS DISTINCT FROM upper(e.flat_model) THEN 'flat model' END,
            CASE WHEN s.storey_range IS DISTINCT FROM e.storey_range THEN 'storey' END,
            CASE WHEN to_char(d.sale_month, 'YYYY-MM') IS DISTINCT FROM e.month THEN 'month' END,
            CASE WHEN f.date_basis IS DISTINCT FROM
                      CASE WHEN e.month <= '2012-02' THEN 'approval' ELSE 'registration' END
                 THEN 'date basis' END,
            CASE WHEN f.remaining_lease_years IS DISTINCT FROM e.remaining_lease_years THEN 'lease' END
        ) AS wrong
    -- raw_resale is the full list of sales. The foreign key on resale_id already
    -- stops a fact that has no raw row.
    FROM expected e
    LEFT JOIN fact_resale f USING (resale_id)
    LEFT JOIN dim_date d USING (date_key)
    LEFT JOIN dim_building b USING (building_key)
    LEFT JOIN dim_town t ON t.town_key = f.town_key
    LEFT JOIN dim_flat_type ft USING (flat_type_key)
    LEFT JOIN dim_flat_model fm USING (flat_model_key)
    LEFT JOIN dim_storey s USING (storey_key)
)
SELECT source_file, source_row, wrong
FROM compared
WHERE wrong <> '';
