CREATE TABLE component (
    id TEXT PRIMARY KEY, fold INTEGER NOT NULL CHECK(fold BETWEEN 0 AND 2)
);
CREATE TABLE view (
    component_id TEXT REFERENCES component, position INTEGER CHECK(position BETWEEN 0 AND 7),
    image_key TEXT UNIQUE NOT NULL, width INTEGER NOT NULL CHECK(width>0),
    height INTEGER NOT NULL CHECK(height>0), marked_pixels INTEGER NOT NULL,
    image_sha256 TEXT NOT NULL,
    CHECK(marked_pixels BETWEEN 0 AND width*height),
    PRIMARY KEY(component_id,position)
) WITHOUT ROWID;
CREATE VIEW inventory AS
SELECT v.*, c.fold, marked_pixels>0 AS positive,
       1.0*marked_pixels/(width*height) AS mask_fraction
FROM view v JOIN component c ON c.id=v.component_id;
CREATE INDEX view_digest ON view(image_sha256,image_key);
CREATE VIEW analysis_view AS
SELECT i.* FROM inventory i
WHERE image_key=(SELECT MIN(v.image_key) FROM view v WHERE v.image_sha256=i.image_sha256);
CREATE VIEW duplicate_audit AS
SELECT image_sha256, MIN(image_key) AS retained, MAX(image_key) AS other,
       COUNT(*) AS copies, COUNT(DISTINCT fold) AS folds, MIN(marked_pixels) AS min_area,
       MAX(marked_pixels) AS max_area FROM inventory GROUP BY image_sha256 HAVING COUNT(*)>1;
CREATE VIEW component_quality AS
SELECT component_id, fold, COUNT(*) AS views, 8-COUNT(*) AS absent_positions,
       SUM(positive) AS marked_views, SUM(marked_pixels) AS marked_pixels
FROM inventory GROUP BY component_id, fold;
CREATE VIEW position_profile AS
SELECT position, COUNT(*) AS views, SUM(positive) AS marked_views,
       AVG(positive) AS marked_share FROM inventory GROUP BY position;
