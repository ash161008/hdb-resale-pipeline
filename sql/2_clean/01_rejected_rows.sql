-- Test every value before anything converts it. The first problem found is the
-- reason given. "IS NOT TRUE" also catches missing values, because a comparison
-- with NULL gives NULL and not false.
CREATE TABLE rejected_rows AS
SELECT source_file, source_row, reason
FROM (
    SELECT r.source_file, r.source_row,
        CASE
            WHEN (r.month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$') IS NOT TRUE
                THEN 'month is not a real month: ' || coalesce(r.month, 'empty')
            WHEN r.month NOT BETWEEN f.allowed_from AND f.allowed_to
                THEN 'month does not belong in this file: ' || r.month
            WHEN r.town IS NULL OR r.block IS NULL OR r.street_name IS NULL
              OR r.flat_type IS NULL OR r.flat_model IS NULL
                THEN 'town, block, street, flat type or flat model is empty'
            WHEN (r.resale_price ~ '^[0-9]+([.][0-9]+)?$') IS NOT TRUE
                THEN 'price is not a number: ' || coalesce(r.resale_price, 'empty')
            WHEN r.resale_price::numeric = 0
                THEN 'price is zero'
            WHEN (r.floor_area_sqm ~ '^[0-9]+([.][0-9]+)?$') IS NOT TRUE
                THEN 'floor area is not a number: ' || coalesce(r.floor_area_sqm, 'empty')
            WHEN r.floor_area_sqm::numeric = 0
                THEN 'floor area is zero'
            WHEN (r.lease_commence_date ~ '^(19|20)[0-9]{2}$') IS NOT TRUE
                THEN 'lease start is not a year: ' || coalesce(r.lease_commence_date, 'empty')
            WHEN (r.storey_range ~ '^[0-9]{2} TO [0-9]{2}$') IS NOT TRUE
                THEN 'storey range is unreadable: ' || coalesce(r.storey_range, 'empty')
            WHEN f.lease_format = 'years'
             AND (r.remaining_lease ~ '^[0-9]{1,2}$') IS NOT TRUE
                THEN 'remaining lease is unreadable: ' || coalesce(r.remaining_lease, 'empty')
            WHEN f.lease_format = 'years_months'
             AND (r.remaining_lease ~ '^[0-9]{1,2} years?( (0?[0-9]|1[01]) months?)?$') IS NOT TRUE
                THEN 'remaining lease is unreadable: ' || coalesce(r.remaining_lease, 'empty')
        END AS reason
    FROM raw_resale r
    JOIN source_files f USING (source_file)
) AS tested
WHERE reason IS NOT NULL;
