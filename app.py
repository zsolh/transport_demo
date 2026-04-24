import os

from flask import Flask, flash, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_


app = Flask(__name__, static_folder="static", static_url_path="/static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "transport-demo-secret")

database_url = os.environ.get("DATABASE_URL", "sqlite:///transport_demo.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Cargo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    origin = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    weight_tons = db.Column(db.Float, nullable=False)
    volume_m3 = db.Column(db.Float, nullable=False)
    ready_date = db.Column(db.String(50), nullable=False)
    price_eur = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(30), default="Open")
    notes = db.Column(db.String(255), default="")

    @property
    def lane(self):
        return f"{self.origin} -> {self.destination}"


class Truck(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    carrier = db.Column(db.String(120), nullable=False)
    vehicle_type = db.Column(db.String(80), nullable=False)
    origin = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    capacity_tons = db.Column(db.Float, nullable=False)
    available_date = db.Column(db.String(50), nullable=False)
    contact = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), default="Available")

    @property
    def lane(self):
        return f"{self.origin} -> {self.destination}"


def seed_demo_data():
    if not Cargo.query.first():
        db.session.add_all(
            [
                Cargo(
                    reference="C-1001",
                    title="Electronics pallets",
                    origin="Berlin",
                    destination="Hamburg",
                    weight_tons=6,
                    volume_m3=18,
                    ready_date="2026-05-01",
                    price_eur=780,
                    notes="Stackable freight, loading before noon.",
                ),
                Cargo(
                    reference="C-1002",
                    title="Furniture shipment",
                    origin="Warsaw",
                    destination="Prague",
                    weight_tons=12.5,
                    volume_m3=30,
                    ready_date="2026-05-03",
                    price_eur=1200,
                    notes="Requires careful handling.",
                ),
                Cargo(
                    reference="C-1003",
                    title="Pharma goods",
                    origin="Vienna",
                    destination="Zurich",
                    weight_tons=3.2,
                    volume_m3=8.5,
                    ready_date="2026-05-02",
                    price_eur=950,
                    notes="Temperature-controlled load.",
                ),
            ]
        )

    if not Truck.query.first():
        db.session.add_all(
            [
                Truck(
                    carrier="Alpha Transport",
                    vehicle_type="Tilt trailer",
                    origin="Berlin",
                    destination="Hamburg",
                    capacity_tons=10,
                    available_date="2026-05-01",
                    contact="dispatch@alpha.example",
                ),
                Truck(
                    carrier="Danube Logistics",
                    vehicle_type="Mega trailer",
                    origin="Vienna",
                    destination="Zurich",
                    capacity_tons=8,
                    available_date="2026-05-02",
                    contact="+36 30 555 0142",
                ),
                Truck(
                    carrier="EuroFreight",
                    vehicle_type="Box truck",
                    origin="Prague",
                    destination="Munich",
                    capacity_tons=7.5,
                    available_date="2026-05-04",
                    contact="ops@eurofreight.example",
                ),
            ]
        )

    db.session.commit()


with app.app_context():
    db.create_all()
    seed_demo_data()


def search_filter(model, fields, query):
    if not query:
        return model.query.order_by(model.id.desc()).all()

    clauses = [field.ilike(f"%{query}%") for field in fields]
    return model.query.filter(or_(*clauses)).order_by(model.id.desc()).all()


def build_matches():
    matches = []
    for cargo in Cargo.query.filter_by(status="Open").all():
        for truck in Truck.query.filter_by(status="Available").all():
            score = 0
            reasons = []

            if cargo.origin.lower() == truck.origin.lower():
                score += 2
                reasons.append("same origin")
            elif cargo.origin.lower() in truck.origin.lower() or truck.origin.lower() in cargo.origin.lower():
                score += 1
                reasons.append("near origin")

            if cargo.destination.lower() == truck.destination.lower():
                score += 2
                reasons.append("same destination")
            elif cargo.destination.lower() in truck.destination.lower() or truck.destination.lower() in cargo.destination.lower():
                score += 1
                reasons.append("near destination")

            if truck.capacity_tons >= cargo.weight_tons:
                score += 2
                reasons.append("capacity fits")

            if cargo.ready_date == truck.available_date:
                score += 1
                reasons.append("same date")

            if score >= 3:
                quality = "Excellent" if score >= 7 else "Strong" if score >= 5 else "Possible"
                matches.append(
                    {
                        "cargo": cargo,
                        "truck": truck,
                        "score": score,
                        "quality": quality,
                        "reasons": ", ".join(reasons),
                    }
                )

    return sorted(matches, key=lambda item: item["score"], reverse=True)


@app.route("/")
def dashboard():
    return render_template(
        "dashboard.html",
        cargo_count=Cargo.query.count(),
        truck_count=Truck.query.count(),
        open_cargo=Cargo.query.filter_by(status="Open").count(),
        available_trucks=Truck.query.filter_by(status="Available").count(),
        newest_cargo=Cargo.query.order_by(Cargo.id.desc()).limit(3).all(),
        newest_trucks=Truck.query.order_by(Truck.id.desc()).limit(3).all(),
        matches=build_matches()[:3],
    )


@app.route("/cargo")
def cargo_board():
    query = request.args.get("search", "").strip()
    cargo = search_filter(Cargo, [Cargo.reference, Cargo.title, Cargo.origin, Cargo.destination], query)
    return render_template("cargo.html", cargo=cargo, search=query)


@app.route("/trucks")
def truck_board():
    query = request.args.get("search", "").strip()
    trucks = search_filter(Truck, [Truck.carrier, Truck.vehicle_type, Truck.origin, Truck.destination], query)
    return render_template("trucks.html", trucks=trucks, search=query)


@app.route("/cargo/new", methods=["GET", "POST"])
def new_cargo():
    if request.method == "POST":
        cargo = Cargo(
            reference=request.form["reference"].strip(),
            title=request.form["title"].strip(),
            origin=request.form["origin"].strip(),
            destination=request.form["destination"].strip(),
            weight_tons=float(request.form["weight_tons"]),
            volume_m3=float(request.form["volume_m3"]),
            ready_date=request.form["ready_date"],
            price_eur=int(request.form["price_eur"]) if request.form.get("price_eur") else None,
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(cargo)
        db.session.commit()
        flash("Cargo request published.")
        return redirect(url_for("cargo_board"))

    return render_template("cargo_form.html")


@app.route("/trucks/new", methods=["GET", "POST"])
def new_truck():
    if request.method == "POST":
        truck = Truck(
            carrier=request.form["carrier"].strip(),
            vehicle_type=request.form["vehicle_type"].strip(),
            origin=request.form["origin"].strip(),
            destination=request.form["destination"].strip(),
            capacity_tons=float(request.form["capacity_tons"]),
            available_date=request.form["available_date"],
            contact=request.form["contact"].strip(),
        )
        db.session.add(truck)
        db.session.commit()
        flash("Truck offer published.")
        return redirect(url_for("truck_board"))

    return render_template("truck_form.html")


@app.route("/matches")
def matches():
    return render_template("matches.html", matches=build_matches())


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
