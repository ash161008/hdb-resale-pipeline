-- What changed between two releases, by file and month.
-- {old} and {new} are filled in by report.py with the two schema names.
--
-- EXCEPT ALL keeps count of identical rows: if the old release has three equal
-- sales and the new one has two, one row is reported as removed. Plain EXCEPT
-- would hide that. A sale whose price was edited shows as one removed row and
-- one added row, because the source has no sale number to match them by.
WITH old_rows AS (
    SELECT source_file, month, town, flat_type, block, street_name, storey_range, floor_area_sqm,
           flat_model, lease_commence_date, remaining_lease, resale_price
    FROM {old}.raw_resale
),
new_rows AS (
    SELECT source_file, month, town, flat_type, block, street_name, storey_range, floor_area_sqm,
           flat_model, lease_commence_date, remaining_lease, resale_price
    FROM {new}.raw_resale
),
changes AS (
    SELECT 'removed' AS change, r.* FROM (TABLE old_rows EXCEPT ALL TABLE new_rows) r
    UNION ALL
    SELECT 'added' AS change, a.* FROM (TABLE new_rows EXCEPT ALL TABLE old_rows) a
)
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
