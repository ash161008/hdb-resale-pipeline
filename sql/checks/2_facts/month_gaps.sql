-- Every month between the first and the last must have at least one sale.
SELECT expected.month::date AS missing_month
FROM generate_series(
    (SELECT min(sale_month) FROM dim_date),
    (SELECT max(sale_month) FROM dim_date),
    INTERVAL '1 month'
) AS expected(month)
LEFT JOIN dim_date d ON d.sale_month = expected.month
WHERE d.date_key IS NULL;
