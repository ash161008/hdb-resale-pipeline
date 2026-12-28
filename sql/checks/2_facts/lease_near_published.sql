-- Our lease figure counts whole calendar years. HDB counts from the real start
-- date, so the two should differ by about a year at most. In December 2026 the
-- widest gap was 1 year (2015-16 file) and 14 months (2017 file, 3 sales).
-- A wider gap means a wrong lease year.
SELECT c.resale_id, c.sale_month, f.remaining_lease_years, c.published_lease_years, c.published_lease_months
FROM fact_resale f
JOIN clean_resale c USING (resale_id)
WHERE (c.published_lease_months IS NOT NULL
       AND abs(f.remaining_lease_years * 12 - c.published_lease_months) > 14)
   OR (c.published_lease_months IS NULL
       AND abs(f.remaining_lease_years - c.published_lease_years) > 1);
