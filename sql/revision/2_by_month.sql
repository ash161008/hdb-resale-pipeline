-- Count the changes by file and month.
SELECT
    c.source_file,
    c.month,
    CASE
        WHEN f.still_growing AND c.month > f.allowed_to THEN 'new month'
        -- The old release was downloaded during this month, so more sales were due.
        WHEN f.still_growing AND c.month = f.allowed_to THEN 'month still filling'
        ELSE 'edit to an old month'
    END                                                              AS kind,
    count(*) FILTER (WHERE change = 'added')                         AS rows_added,
    count(*) FILTER (WHERE change = 'removed')                       AS rows_removed,
    coalesce(sum(c.resale_price::numeric) FILTER (WHERE change = 'added'), 0)
      - coalesce(sum(c.resale_price::numeric) FILTER (WHERE change = 'removed'), 0) AS price_change
FROM changes c
JOIN {old}.source_files f USING (source_file)
GROUP BY c.source_file, c.month, kind
ORDER BY c.source_file, c.month;
