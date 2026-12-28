-- Records that must outlive any single release.
CREATE SCHEMA IF NOT EXISTS hdb_live;
CREATE SCHEMA IF NOT EXISTS hdb_admin;

CREATE TABLE IF NOT EXISTS hdb_admin.releases (
    release_id      INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_folder   TEXT NOT NULL,
    downloaded_at   TIMESTAMPTZ NOT NULL,
    -- Hash of the source files alone. Two builds of one download share it.
    files_hash      TEXT NOT NULL,
    -- Hash of the source files plus the code and rules that shaped them.
    fingerprint     TEXT NOT NULL,
    published_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- Filled only when a person accepted a warning.
    accepted_checks TEXT,
    accepted_reason TEXT,
    -- Set when an old release's tables are removed to save space.
    removed_at      TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS hdb_admin.rejected_rows (
    rejected_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    source_folder TEXT NOT NULL,
    source_file   TEXT NOT NULL,
    source_row    INT  NOT NULL,
    reason        TEXT NOT NULL
);
