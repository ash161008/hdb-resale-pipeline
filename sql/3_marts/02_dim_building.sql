-- A date-effective building lookup. Almost every address has one row for all
-- time. A reviewed address can have several, each covering its own dates.
CREATE TABLE dim_building (
    building_key        INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    block               TEXT NOT NULL,
    street_name         TEXT NOT NULL,
    town                TEXT NOT NULL,
    lease_commence_year INT  NOT NULL,
    valid_from          DATE NOT NULL,
    -- The first day this row no longer applies.
    valid_to            DATE NOT NULL,
    -- Our estimate, not a published value. Empty if nothing sold since 2017.
    -- lease_commence_year stays the figure that everything else uses.
    estimated_lease_start DATE,
    UNIQUE (block, street_name, valid_from)
);

INSERT INTO dim_building (block, street_name, town, lease_commence_year, valid_from, valid_to)
SELECT DISTINCT
    c.block,
    c.street_name,
    c.town,
    -- The building checks have already proved that an address with no rule has
    -- exactly one lease year, so DISTINCT gives one row per address here.
    coalesce(r.lease_commence_year, c.lease_commence_year),
    coalesce(r.valid_from, DATE '1900-01-01'),
    coalesce(r.valid_to, DATE '9999-12-31')
FROM clean_resale c
LEFT JOIN building_rules r USING (block, street_name)
ORDER BY 1, 2, 5;

-- Sales in one building often imply start months that differ by a month or two.
-- The most common month wins. On a tie, mode() takes the earliest.
UPDATE dim_building b
SET estimated_lease_start = estimate.lease_start
FROM (
    SELECT d.building_key, mode() WITHIN GROUP (ORDER BY c.implied_lease_start) AS lease_start
    FROM clean_resale c
    JOIN dim_building d
      ON d.block = c.block
     AND d.street_name = c.street_name
     AND c.sale_month >= d.valid_from
     AND c.sale_month < d.valid_to
    WHERE c.implied_lease_start IS NOT NULL
    GROUP BY d.building_key
) AS estimate
WHERE estimate.building_key = b.building_key;

ANALYZE dim_building;
