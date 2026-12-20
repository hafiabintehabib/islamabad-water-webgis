-- Run in pgAdmin Query Tool while connected to the database "islamabad_water"
CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS service_areas;
DROP TABLE IF EXISTS facilities;

CREATE TABLE facilities (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120) NOT NULL,
    ftype       VARCHAR(30)  NOT NULL CHECK (ftype IN ('reservoir','tube_well','distribution_point')),
    sector      VARCHAR(40),
    capacity_m3 INTEGER,
    status      VARCHAR(20) DEFAULT 'operational',
    geom        geometry(Point, 4326) NOT NULL
);

CREATE TABLE service_areas (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(120),
    facility_id INTEGER REFERENCES facilities(id) ON DELETE CASCADE,
    geom        geometry(Polygon, 4326) NOT NULL
);

CREATE INDEX facilities_geom_idx    ON facilities    USING GIST (geom);
CREATE INDEX service_areas_geom_idx ON service_areas USING GIST (geom);

-- SAMPLE DATA: coordinates are approximate/illustrative.
-- Replace with real CDA/WASA data (digitised in QGIS or collected from official sources).
INSERT INTO facilities (name, ftype, sector, capacity_m3, status, geom) VALUES
('Sector F-6 Reservoir',   'reservoir', 'F-6', 4500, 'operational', ST_SetSRID(ST_MakePoint(73.0795,33.7295),4326)),
('Sector G-9 Reservoir',   'reservoir', 'G-9', 6000, 'operational', ST_SetSRID(ST_MakePoint(73.0380,33.6990),4326)),
('Sector I-8 Reservoir',   'reservoir', 'I-8', 3500, 'maintenance', ST_SetSRID(ST_MakePoint(73.0750,33.6650),4326)),
('Sector H-8 Reservoir',   'reservoir', 'H-8', 5000, 'operational', ST_SetSRID(ST_MakePoint(73.0580,33.6840),4326)),
('F-7 Tube Well 1',        'tube_well', 'F-7', 1200, 'operational', ST_SetSRID(ST_MakePoint(73.0560,33.7215),4326)),
('E-7 Tube Well 1',        'tube_well', 'E-7', 1000, 'operational', ST_SetSRID(ST_MakePoint(73.0500,33.7210),4326)),
('G-10 Tube Well 1',       'tube_well', 'G-10', 1500, 'operational', ST_SetSRID(ST_MakePoint(73.0150,33.6800),4326)),
('I-10 Tube Well 1',       'tube_well', 'I-10', 1100, 'out_of_service', ST_SetSRID(ST_MakePoint(73.0300,33.6450),4326)),
('F-6 Distribution Point', 'distribution_point', 'F-6', NULL, 'operational', ST_SetSRID(ST_MakePoint(73.0830,33.7280),4326)),
('G-9 Distribution Point', 'distribution_point', 'G-9', NULL, 'operational', ST_SetSRID(ST_MakePoint(73.0420,33.7010),4326)),
('H-8 Distribution Point', 'distribution_point', 'H-8', NULL, 'operational', ST_SetSRID(ST_MakePoint(73.0610,33.6870),4326)),
('I-8 Distribution Point', 'distribution_point', 'I-8', NULL, 'operational', ST_SetSRID(ST_MakePoint(73.0720,33.6620),4326));

-- Service areas: buffers around reservoirs (1.5 km) and tube wells (0.8 km), computed on geography so metres are real.
INSERT INTO service_areas (name, facility_id, geom)
SELECT name || ' service area', id,
       ST_Buffer(geom::geography, CASE WHEN ftype='reservoir' THEN 1500 ELSE 800 END)::geometry
FROM facilities WHERE ftype IN ('reservoir','tube_well');
