SELECT source_file, month FROM hdb_live.raw_resale
EXCEPT
SELECT source_file, month FROM raw_resale;
