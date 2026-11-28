-- Compare the source catalog and the evaluation cohort.
SELECT 'source' AS cohort, COUNT(*) AS views, COUNT(DISTINCT component_id) AS items,
       SUM(positive) AS marked FROM inventory
UNION ALL
SELECT 'analysis', COUNT(*), COUNT(DISTINCT component_id), SUM(positive) FROM analysis_view;

-- Locate missing views without treating a missing photograph as a clean surface.
WITH positions(position) AS (VALUES (0),(1),(2),(3),(4),(5),(6),(7))
SELECT c.id, p.position FROM component c CROSS JOIN positions p
LEFT JOIN view v ON v.component_id = c.id AND v.position = p.position
WHERE v.image_key IS NULL ORDER BY c.id, p.position;

-- Prioritize duplicate images with conflicting mask areas for annotation review.
SELECT retained, other, folds, min_area, max_area, max_area-min_area AS difference
FROM duplicate_audit ORDER BY difference DESC, retained;

-- Confirm usable denominators before cross-validation.
SELECT fold, COUNT(DISTINCT component_id) AS items, COUNT(*) AS views,
       SUM(positive) AS marked, ROUND(AVG(positive),4) AS marked_view_share
FROM analysis_view GROUP BY fold ORDER BY fold;
