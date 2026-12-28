-- An address with two lease years or two towns needs a person to look at it and
-- write a rule. The build must never choose for itself.
SELECT block, street_name,
       array_agg(DISTINCT clean_resale.lease_commence_year) AS lease_years,
       array_agg(DISTINCT town) AS towns
FROM clean_resale
LEFT JOIN building_rules r USING (block, street_name)
GROUP BY block, street_name
HAVING count(DISTINCT town) > 1
    OR (count(DISTINCT clean_resale.lease_commence_year) > 1 AND count(r.block) = 0);
