-- Every source column is TEXT so one bad value cannot stop the load.
-- Bad values are found and reported later, in 2_clean.
CREATE TABLE raw_resale (
    resale_id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    month               TEXT,
    town                TEXT,
    flat_type           TEXT,
    block               TEXT,
    street_name         TEXT,
    storey_range        TEXT,
    floor_area_sqm      TEXT,
    flat_model          TEXT,
    lease_commence_date TEXT,
    remaining_lease     TEXT,
    resale_price        TEXT,
    source_file         TEXT NOT NULL,
    -- Row 1 is the first row after the header.
    source_row          INT  NOT NULL,
    -- Identical sales are real published records, so only the position in the
    -- file is unique, never the content.
    UNIQUE (source_file, source_row)
);
