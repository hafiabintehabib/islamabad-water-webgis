# Islamabad Water Supply and Distribution Web GIS (MET418)

Stack: PostgreSQL/PostGIS, Flask + GeoAlchemy2 REST API, Leaflet frontend, GeoJSON.

## Setup
1. In pgAdmin: right-click Databases > Create > Database, name it `islamabad_water`.
2. Open Query Tool on that database, paste and run `schema.sql`.
3. In a terminal inside this folder:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   set DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/islamabad_water
   python app.py
   ```
4. Open http://127.0.0.1:5000

## API
| Endpoint | Spatial function |
|---|---|
| /api/facilities?type= | infrastructure layers (GeoJSON) |
| /api/service-areas | service-area polygons |
| /api/nearest?lat&lon&limit&type | ST_Distance + KNN (<->) |
| /api/within?lat&lon&radius | ST_DWithin |
| /api/served?lat&lon | ST_Intersects |
| /api/search?q= | name/sector search |

The seed data is illustrative. Replace it with real data (CDA/WASA, OSM, or digitised in QGIS).
