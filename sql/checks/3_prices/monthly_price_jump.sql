-- The limit is 30% up, or the same size down, from one month to the next.
-- Measured on all 444 months from 1990 to 2026: the biggest rise was 24.5%
-- (May 1993), the next was 8.6%, and the biggest fall was 4.5%. So 30% sits just
-- above anything that has really happened. It catches a file with prices in the
-- wrong unit. It does not catch a small error, such as one month 10% too high.
WITH monthly AS (
    SELECT sale_month,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY price_per_sqm) AS median_price
    FROM clean_resale
    GROUP BY sale_month
),
steps AS (
    SELECT sale_month, median_price,
           lag(median_price) OVER (ORDER BY sale_month) AS month_before
    FROM monthly
)
SELECT sale_month, round(month_before::numeric) AS month_before, round(median_price::numeric) AS median_price
FROM steps
WHERE median_price > month_before * 1.30
   OR median_price < month_before / 1.30;
