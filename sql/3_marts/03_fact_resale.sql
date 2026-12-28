-- One row per published sale record.
CREATE TABLE fact_resale (
    resale_id             INT     PRIMARY KEY REFERENCES raw_resale,
    date_key              INT     NOT NULL REFERENCES dim_date,
    building_key          INT     NOT NULL REFERENCES dim_building,
    town_key              INT     NOT NULL REFERENCES dim_town,
    flat_type_key         INT     NOT NULL REFERENCES dim_flat_type,
    flat_model_key        INT     NOT NULL REFERENCES dim_flat_model,
    storey_key            INT     NOT NULL REFERENCES dim_storey,
    floor_area_sqm        NUMERIC NOT NULL,
    resale_price          NUMERIC NOT NULL,
    price_per_sqm         NUMERIC NOT NULL,
    -- Whole years, from the building's lease year, so the reviewed corrections
    -- in building_rules reach every sale.
    remaining_lease_years INT     NOT NULL,
    date_basis            TEXT    NOT NULL,
    -- How far this sale's own lease start is from its building's estimate.
    -- Empty before 2017, when no months were published.
    lease_start_gap_months INT,
    -- True beyond 3 months. In December 2026 the number of sales fell steeply up
    -- to a gap of about 3 months and then levelled off, so bigger gaps are not the
    -- usual month or two of noise. That was 250 sales in 247,694.
    lease_start_is_odd    BOOLEAN
);

INSERT INTO fact_resale (
    resale_id, date_key, building_key, town_key, flat_type_key, flat_model_key,
    storey_key, floor_area_sqm, resale_price, price_per_sqm,
    remaining_lease_years, date_basis, lease_start_gap_months, lease_start_is_odd
)
SELECT
    c.resale_id,
    d.date_key,
    b.building_key,
    t.town_key,
    ft.flat_type_key,
    fm.flat_model_key,
    s.storey_key,
    c.floor_area_sqm,
    c.resale_price,
    c.price_per_sqm,
    99 - (d.year - b.lease_commence_year),
    c.date_basis,
    gap.months,
    abs(gap.months) > 3
FROM clean_resale c
JOIN dim_date d USING (sale_month)
JOIN dim_town t USING (town)
JOIN dim_flat_type ft USING (flat_type)
JOIN dim_flat_model fm USING (flat_model)
JOIN dim_storey s USING (storey_range)
JOIN dim_building b
  ON b.block = c.block
 AND b.street_name = c.street_name
 AND c.sale_month >= b.valid_from
 AND c.sale_month < b.valid_to
CROSS JOIN LATERAL (
    SELECT ((extract(year FROM c.implied_lease_start) - extract(year FROM b.estimated_lease_start)) * 12
          + extract(month FROM c.implied_lease_start) - extract(month FROM b.estimated_lease_start))::int
) AS gap(months);

ANALYZE fact_resale;
