-- Typed values. This runs only when rejected_rows is empty, so no cast can fail.
CREATE TABLE clean_resale AS
SELECT
    r.resale_id,
    (r.month || '-01')::date                      AS sale_month,
    r.town,
    -- One flat type, spelled two ways: a space up to 1999 and a hyphen from 2000.
    replace(r.flat_type, 'MULTI GENERATION', 'MULTI-GENERATION') AS flat_type,
    r.block,
    r.street_name,
    r.storey_range,
    r.floor_area_sqm::numeric                     AS floor_area_sqm,
    -- The 1990-1999 file writes MODEL A where later files write Model A.
    upper(r.flat_model)                           AS flat_model,
    r.lease_commence_date::int                    AS lease_commence_year,
    -- "70" and "61 years 04 months" both start with the whole years.
    split_part(r.remaining_lease, ' ', 1)::int    AS published_lease_years,
    -- Only the 2017 file gives months. "48 years" means 48 years and 0 months.
    CASE WHEN f.lease_format = 'years_months' THEN
        split_part(r.remaining_lease, ' ', 1)::int * 12
        + coalesce(nullif(split_part(r.remaining_lease, ' ', 3), '')::int, 0)
    END                                           AS published_lease_months,
    -- A lease runs 99 years (1188 months), so the months already used up lead
    -- back to the month it began.
    CASE WHEN f.lease_format = 'years_months' THEN
        ((r.month || '-01')::date - make_interval(months => 1188
            - split_part(r.remaining_lease, ' ', 1)::int * 12
            - coalesce(nullif(split_part(r.remaining_lease, ' ', 3), '')::int, 0)))::date
    END                                           AS implied_lease_start,
    r.resale_price::numeric                       AS resale_price,
    r.resale_price::numeric / r.floor_area_sqm::numeric AS price_per_sqm,
    f.date_basis
FROM raw_resale r
JOIN source_files f USING (source_file);

ALTER TABLE clean_resale ADD PRIMARY KEY (resale_id);
ANALYZE clean_resale;
