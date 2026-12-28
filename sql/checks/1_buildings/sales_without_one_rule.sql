-- At a reviewed address every sale must fall inside exactly one rule, and must
-- show a lease year that the rule already explains.
SELECT c.resale_id, c.block, c.street_name, c.sale_month, c.lease_commence_year
FROM clean_resale c
WHERE (c.block, c.street_name) IN (SELECT block, street_name FROM building_rules)
  AND (
      SELECT count(*)
      FROM building_rules r
      WHERE r.block = c.block
        AND r.street_name = c.street_name
        AND c.sale_month >= r.valid_from
        AND c.sale_month < r.valid_to
        AND c.lease_commence_year = ANY (r.accepted_source_years)
  ) <> 1;
