-- One row per source file: what was downloaded, and what the publisher says it holds.
CREATE TABLE source_files (
    source_file   TEXT PRIMARY KEY,
    dataset_id    TEXT NOT NULL,
    sha256        TEXT NOT NULL,
    row_count     INT  NOT NULL,
    first_month   TEXT NOT NULL,
    last_month    TEXT NOT NULL,
    -- approval up to 2012-02, registration from 2012-03
    date_basis    TEXT NOT NULL,
    -- none, years ("70") or years_months ("61 years 04 months")
    lease_format  TEXT NOT NULL,
    allowed_from  TEXT NOT NULL,
    allowed_to    TEXT NOT NULL,
    still_growing BOOLEAN NOT NULL
);
