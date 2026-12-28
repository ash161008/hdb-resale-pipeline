-- Two rules for one address must not cover the same day.
SELECT a.block, a.street_name, a.valid_from, a.valid_to, b.valid_from AS other_from, b.valid_to AS other_to
FROM building_rules a
JOIN building_rules b USING (block, street_name)
WHERE a.rule_id < b.rule_id  -- compare each pair of rules once
  AND a.valid_from < b.valid_to
  AND b.valid_from < a.valid_to;
