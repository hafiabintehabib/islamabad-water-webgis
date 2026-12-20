import json, os
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from geoalchemy2 import Geometry, Geography
from sqlalchemy import func, cast

app = Flask(__name__, static_folder="static")
CORS(app)
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "postgresql://postgres:YOUR_PASSWORD@localhost:5432/islamabad_water")
db = SQLAlchemy(app)


class Facility(db.Model):
    __tablename__ = "facilities"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    ftype = db.Column(db.String(30))
    sector = db.Column(db.String(40))
    capacity_m3 = db.Column(db.Integer)
    status = db.Column(db.String(20))
    geom = db.Column(Geometry("POINT", 4326))

    def props(self):
        return {"id": self.id, "name": self.name, "type": self.ftype, "sector": self.sector,
                "capacity_m3": self.capacity_m3, "status": self.status}


class ServiceArea(db.Model):
    __tablename__ = "service_areas"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    facility_id = db.Column(db.Integer, db.ForeignKey("facilities.id"))
    geom = db.Column(Geometry("POLYGON", 4326))


def collection(features):
    return jsonify({"type": "FeatureCollection", "features": features})


def facility_features(rows):
    """rows: (Facility, geojson_str, distance_or_None)"""
    out = []
    for f, gj, d in rows:
        p = f.props()
        if d is not None:
            p["distance_m"] = round(d, 1)
        out.append({"type": "Feature", "geometry": json.loads(gj), "properties": p})
    return out


def point_from_request():
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
    except (KeyError, ValueError):
        return None
    return func.ST_SetSRID(func.ST_MakePoint(lon, lat), 4326)


def base_query(pt=None):
    cols = [Facility, func.ST_AsGeoJSON(Facility.geom)]
    cols.append(func.ST_Distance(cast(Facility.geom, Geography), cast(pt, Geography))
                if pt is not None else db.literal(None))
    return db.session.query(*cols)


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


# 1. Infrastructure mapping: all facilities (optional ?type=reservoir|tube_well|distribution_point)
@app.route("/api/facilities")
def facilities():
    q = base_query()
    if request.args.get("type"):
        q = q.filter(Facility.ftype == request.args["type"])
    return collection(facility_features(q.all()))


# 2. Service-area visualization
@app.route("/api/service-areas")
def service_areas():
    rows = db.session.query(ServiceArea, func.ST_AsGeoJSON(ServiceArea.geom),
                            Facility.ftype).join(Facility, Facility.id == ServiceArea.facility_id).all()
    return collection([{"type": "Feature", "geometry": json.loads(gj),
                        "properties": {"id": s.id, "name": s.name, "type": t}} for s, gj, t in rows])


# Spatial query 1 - ST_Distance + KNN: nearest water facilities to a point
@app.route("/api/nearest")
def nearest():
    pt = point_from_request()
    if pt is None:
        return jsonify(error="lat and lon required"), 400
    n = min(int(request.args.get("limit", 3)), 20)
    q = base_query(pt)
    if request.args.get("type"):
        q = q.filter(Facility.ftype == request.args["type"])
    q = q.order_by(Facility.geom.op("<->")(pt)).limit(n)
    return collection(facility_features(q.all()))


# Spatial query 2 - ST_DWithin: facilities within a radius (metres)
@app.route("/api/within")
def within():
    pt = point_from_request()
    if pt is None:
        return jsonify(error="lat and lon required"), 400
    radius = float(request.args.get("radius", 1000))
    q = base_query(pt).filter(
        func.ST_DWithin(cast(Facility.geom, Geography), cast(pt, Geography), radius)
    ).order_by(func.ST_Distance(cast(Facility.geom, Geography), cast(pt, Geography)))
    return collection(facility_features(q.all()))


# Spatial query 3 - ST_Intersects: which service areas cover a clicked point
@app.route("/api/served")
def served():
    pt = point_from_request()
    if pt is None:
        return jsonify(error="lat and lon required"), 400
    rows = db.session.query(ServiceArea, func.ST_AsGeoJSON(ServiceArea.geom)).filter(
        func.ST_Intersects(ServiceArea.geom, pt)).all()
    return collection([{"type": "Feature", "geometry": json.loads(gj),
                        "properties": {"id": s.id, "name": s.name}} for s, gj in rows])


# Search by name or sector
@app.route("/api/search")
def search():
    term = f"%{request.args.get('q', '').strip()}%"
    q = base_query().filter(db.or_(Facility.name.ilike(term), Facility.sector.ilike(term)))
    return collection(facility_features(q.all()))


if __name__ == "__main__":
    app.run(debug=False)
