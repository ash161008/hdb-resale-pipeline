-- Each file must arrive with the rows counted at download, and must start and
-- end where the publisher says it does. The newest file has no fixed end.
SELECT f.source_file, f.row_count, count(r.resale_id) AS loaded,
       min(r.month) AS first_month, max(r.month) AS last_month
FROM source_files f
LEFT JOIN raw_resale r USING (source_file)
GROUP BY f.source_file
HAVING count(r.resale_id) <> f.row_count
    OR min(r.month) IS DISTINCT FROM f.allowed_from
    OR (NOT f.still_growing AND max(r.month) IS DISTINCT FROM f.allowed_to);
