-- hdb_live still shows the old release while the new one is being built.
SELECT old.source_file, old.row_count AS old_rows, new.row_count AS new_rows
FROM hdb_live.source_files old
JOIN source_files new USING (source_file)
WHERE new.row_count < old.row_count;
