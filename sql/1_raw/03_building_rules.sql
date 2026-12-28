-- Filled from conf/building_rules.csv.
CREATE TABLE building_rules (
    rule_id               INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    block                 TEXT  NOT NULL,
    street_name           TEXT  NOT NULL,
    lease_commence_year   INT   NOT NULL,
    valid_from            DATE  NOT NULL,
    valid_to              DATE  NOT NULL,
    -- The lease years the source files are known to print for this building.
    accepted_source_years INT[] NOT NULL,
    evidence              TEXT  NOT NULL,
    CHECK (valid_from < valid_to)
);
