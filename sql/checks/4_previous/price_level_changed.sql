-- If every file were wrong by the same factor there would be no jump between
-- months, so compare each month with itself in the old release. Same 30% limit
-- as 3_this_release/monthly_price_jump.sql.
WITH old AS (
    SELECT sale_month, percentile_cont(0.5) WITHIN GROUP (ORDER BY price_per_sqm) AS median_price
    FROM hdb_live.clean_resale GROUP BY sale_month
),
new AS (
    SELECT sale_month, percentile_cont(0.5) WITHIN GROUP (ORDER BY price_per_sqm) AS median_price
    FROM clean_resale GROUP BY sale_month
)
SELECT sale_month, round(old.median_price::numeric) AS old_median, round(new.median_price::numeric) AS new_median
FROM old
JOIN new USING (sale_month)
WHERE new.median_price > old.median_price * 1.30
   OR new.median_price < old.median_price / 1.30;
