SELECT old.source_file, old.last_month AS old_last_month, new.last_month AS new_last_month
FROM hdb_live.source_files old
JOIN source_files new USING (source_file)
WHERE new.last_month < old.last_month;
