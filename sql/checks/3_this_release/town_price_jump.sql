-- One town can go wrong without moving the median of the whole country, so each
-- town's month is also compared with that town's previous 12 months.
--
-- Limit: twice the usual price, or half of it. Measured on every town and month
-- from 1990 to 2026, the furthest real moves were 1.88 times (Bukit Timah, May
-- 1993) and 0.70 times. One town's sales vary a lot from month to month, so this
-- has to be looser than the 30% used for all towns together.
--
-- Minimum: 3 sales. With 1 or 2, a single unusual flat sets the median, and real
-- single sales have come within a hair of half price. This still covers 99.8% of
-- all sales. A town with fewer than 3 sales in a month is not checked that month.
--
-- 12 months are used, not just the month before, because small towns can go
-- months or years without enough sales.
WITH monthly AS (
    SELECT town, sale_month, count(*) AS sales,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY price_per_sqm) AS median_price
    FROM clean_resale
    GROUP BY town, sale_month
    HAVING count(*) >= 3
),
year_before AS (
    SELECT m.town, m.sale_month,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY c.price_per_sqm) AS usual_price
    FROM monthly m
    JOIN clean_resale c
      ON c.town = m.town
     AND c.sale_month < m.sale_month
     AND c.sale_month >= m.sale_month - INTERVAL '12 months'
    GROUP BY m.town, m.sale_month
    HAVING count(*) >= 3
)
SELECT town, sale_month, sales,
       round(usual_price::numeric) AS usual_price, round(median_price::numeric) AS median_price
FROM monthly
JOIN year_before USING (town, sale_month)
WHERE median_price > usual_price * 2
   OR median_price < usual_price / 2
ORDER BY sale_month, town;
