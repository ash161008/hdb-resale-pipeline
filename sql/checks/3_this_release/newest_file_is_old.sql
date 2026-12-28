-- The newest file should reach the download month, or the month before it when
-- the download is early in the month. If it ends sooner, the publisher or the
-- download is behind. This needs no earlier release, so it also protects the
-- first build. allowed_to is the download month for the file that still grows.
SELECT source_file, last_month, allowed_to AS download_month
FROM source_files
WHERE still_growing
  AND (last_month || '-01')::date < (allowed_to || '-01')::date - INTERVAL '1 month';
