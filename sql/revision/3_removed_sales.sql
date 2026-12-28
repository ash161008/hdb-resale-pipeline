-- Did a removed sale come back? Look for an added sale with the same block,
-- street, storey band, floor area and flat model. The same price as well makes it
-- very likely the same sale. A different price may be the same sale edited, or
-- just another flat of the same kind in that block.
SELECT r.month, r.block, r.street_name, r.storey_range, r.resale_price,
       match.month AS match_month, match.resale_price AS match_price,
       CASE
           WHEN match.month IS NULL THEN 'no match'
           WHEN match.resale_price = r.resale_price THEN 'same flat details and price'
           ELSE 'same flat details, other price'
       END AS result
FROM changes r
LEFT JOIN LATERAL (
    SELECT a.month, a.resale_price
    FROM changes a
    WHERE a.change = 'added'
      AND (a.block, a.street_name, a.storey_range, a.floor_area_sqm, a.flat_model)
        = (r.block, r.street_name, r.storey_range, r.floor_area_sqm, r.flat_model)
    -- Prefer a match on price, then the earliest.
    ORDER BY a.resale_price = r.resale_price DESC, a.month
    LIMIT 1
) AS match ON true
WHERE r.change = 'removed'
ORDER BY r.month, r.block;
