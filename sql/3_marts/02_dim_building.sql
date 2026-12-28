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

ANALYZE dim_building;
