-- Every sale that is in one release and not in the other.
-- {old} and {new} are filled in by report.py with the two schema names.
--
-- EXCEPT ALL keeps count of identical rows: if the old release has three equal
-- sales and the new one has two, one row is reported as removed. Plain EXCEPT
-- would hide that. A sale whose price was edited shows as one removed row and
-- one added row, because the source has no sale number to match them by.
CREATE TEMP TABLE changes ON COMMIT DROP AS
WITH old_rows AS (
    SELECT source_file, month, town, flat_type, block, street_name, storey_range, floor_area_sqm,
           flat_model, lease_commence_date, remaining_lease, resale_price
    FROM {old}.raw_resale
),
new_rows AS (
    SELECT source_file, month, town, flat_type, block, street_name, storey_range, floor_area_sqm,
           flat_model, lease_commence_date, remaining_lease, resale_price
    FROM {new}.raw_resale
)
SELECT 'removed' AS change, r.* FROM (TABLE old_rows EXCEPT ALL TABLE new_rows) r
UNION ALL
SELECT 'added' AS change, a.* FROM (TABLE new_rows EXCEPT ALL TABLE old_rows) a;
