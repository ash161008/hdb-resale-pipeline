-- HDB has seven flat types. An eighth is a new spelling or a new product, and
-- either one needs a decision.
SELECT flat_type
FROM dim_flat_type
WHERE flat_type NOT IN ('1 ROOM', '2 ROOM', '3 ROOM', '4 ROOM', '5 ROOM', 'EXECUTIVE', 'MULTI-GENERATION');
