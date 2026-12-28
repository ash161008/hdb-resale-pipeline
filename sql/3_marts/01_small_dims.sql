-- Keys are numbered afresh in every release. They are safe because the whole
-- release is replaced together, but do not store them anywhere else.
CREATE TABLE dim_town (
    town_key   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    town       TEXT NOT NULL UNIQUE
);
INSERT INTO dim_town (town)
SELECT DISTINCT town FROM clean_resale ORDER BY town;

CREATE TABLE dim_flat_type (
    flat_type_key INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flat_type     TEXT NOT NULL UNIQUE
);
INSERT INTO dim_flat_type (flat_type)
SELECT DISTINCT flat_type FROM clean_resale ORDER BY flat_type;

CREATE TABLE dim_flat_model (
    flat_model_key INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    flat_model     TEXT NOT NULL UNIQUE
);
INSERT INTO dim_flat_model (flat_model)
SELECT DISTINCT flat_model FROM clean_resale ORDER BY flat_model;

-- Most bands cover 3 storeys. March to May 2012 also has bands of 5.
CREATE TABLE dim_storey (
    storey_key   INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    storey_range TEXT NOT NULL UNIQUE,
    storey_low   INT  NOT NULL,
    storey_high  INT  NOT NULL,
    CHECK (storey_high - storey_low IN (2, 4))
);
INSERT INTO dim_storey (storey_range, storey_low, storey_high)
SELECT DISTINCT
    storey_range,
    split_part(storey_range, ' TO ', 1)::int,
    split_part(storey_range, ' TO ', 2)::int
FROM clean_resale ORDER BY storey_range;

CREATE TABLE dim_date (
    date_key   INT  PRIMARY KEY,
    sale_month DATE NOT NULL UNIQUE,
    year       INT  NOT NULL,
    month_num  INT  NOT NULL,
    quarter    INT  NOT NULL
);
INSERT INTO dim_date (date_key, sale_month, year, month_num, quarter)
SELECT DISTINCT
    to_char(sale_month, 'YYYYMM')::int,
    sale_month,
    extract(year FROM sale_month)::int,
    extract(month FROM sale_month)::int,
    extract(quarter FROM sale_month)::int
FROM clean_resale ORDER BY sale_month;
