import os
from datetime import datetime

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError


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


class TransportOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(40), nullable=False, unique=True)
    client = db.Column(db.String(120), nullable=False)
    dispatcher = db.Column(db.String(120), nullable=False)
    carrier = db.Column(db.String(120), nullable=False)
    driver = db.Column(db.String(120), nullable=False)
    vehicle_plate = db.Column(db.String(40), nullable=False)
    origin = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    cargo = db.Column(db.String(140), nullable=False)
    pickup_date = db.Column(db.String(50), nullable=False)
    delivery_date = db.Column(db.String(50), nullable=False)
    price_eur = db.Column(db.Integer, nullable=False)
    margin_eur = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(40), default="Booked")
    priority = db.Column(db.String(20), default="Normal")
    eta = db.Column(db.String(80), default="On schedule")
    issue = db.Column(db.String(180), default="")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def lane(self):
        return f"{self.origin} -> {self.destination}"


class OrderEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("transport_order.id"), nullable=False)
    actor = db.Column(db.String(120), nullable=False)
    event_type = db.Column(db.String(80), nullable=False)
    from_status = db.Column(db.String(40), default="")
    to_status = db.Column(db.String(40), default="")
    note = db.Column(db.String(255), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    order = db.relationship("TransportOrder", backref=db.backref("events", lazy=True, order_by="OrderEvent.created_at.desc()"))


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

    if not TransportOrder.query.first():
        orders = [
            TransportOrder(
                order_no="O-24001",
                client="Nord Market",
                dispatcher="Anna Kovacs",
                carrier="Alpha Transport",
                driver="M. Becker",
                vehicle_plate="B-TR 8821",
                origin="Berlin",
                destination="Hamburg",
                cargo="Electronics pallets",
                pickup_date="2026-05-01",
                delivery_date="2026-05-01",
                price_eur=780,
                margin_eur=120,
                status="In transit",
                priority="High",
                eta="Arriving 15:20",
            ),
            TransportOrder(
                order_no="O-24002",
                client="MediCare AG",
                dispatcher="Peter Nagy",
                carrier="Danube Logistics",
                driver="L. Steiner",
                vehicle_plate="W-CL 2204",
                origin="Vienna",
                destination="Zurich",
                cargo="Pharma goods",
                pickup_date="2026-05-02",
                delivery_date="2026-05-03",
                price_eur=950,
                margin_eur=180,
                status="Booked",
                priority="High",
                eta="Awaiting pickup",
                issue="Temperature certificate pending",
            ),
            TransportOrder(
                order_no="O-24003",
                client="HomeLine",
                dispatcher="Anna Kovacs",
                carrier="EuroFreight",
                driver="J. Novak",
                vehicle_plate="PRA 4912",
                origin="Warsaw",
                destination="Prague",
                cargo="Furniture shipment",
                pickup_date="2026-05-03",
                delivery_date="2026-05-04",
                price_eur=1200,
                margin_eur=210,
                status="Delayed",
                priority="Normal",
                eta="Delayed 90 minutes",
                issue="Border queue reported",
            ),
        ]
        db.session.add_all(orders)
        db.session.flush()
        db.session.add_all(
            [
                OrderEvent(order_id=orders[0].id, actor="Anna Kovacs", event_type="Status update", from_status="Loaded", to_status="In transit", note="Driver left Berlin hub."),
                OrderEvent(order_id=orders[1].id, actor="Peter Nagy", event_type="Document check", from_status="Booked", to_status="Booked", note="Client asked for certificate upload."),
                OrderEvent(order_id=orders[2].id, actor="EuroFreight", event_type="Delay", from_status="In transit", to_status="Delayed", note="ETA moved by 90 minutes."),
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


def order_metrics():
    orders = TransportOrder.query.all()
    revenue = sum(order.price_eur for order in orders)
    margin = sum(order.margin_eur for order in orders)
    delayed = sum(1 for order in orders if order.status == "Delayed")
    active = sum(1 for order in orders if order.status not in ["Delivered", "Cancelled"])
    return {
        "active": active,
        "delayed": delayed,
        "revenue": revenue,
        "margin": margin,
        "changes": OrderEvent.query.count(),
    }


def manager_chart_data(orders, events):
    statuses = status_options()
    status_counts = [{"label": status, "value": sum(1 for order in orders if order.status == status)} for status in statuses]
    dispatcher_names = sorted({order.dispatcher for order in orders})
    dispatcher_workload = [
        {"label": name, "value": sum(1 for order in orders if order.dispatcher == name)}
        for name in dispatcher_names
    ]
    finance = [
        {"label": order.order_no, "revenue": order.price_eur, "margin": order.margin_eur}
        for order in orders
    ]
    activity = []
    for event in reversed(events):
        existing = next((item for item in activity if item["label"] == event.created_at.strftime("%H:%M")), None)
        if existing:
            existing["value"] += 1
        else:
            activity.append({"label": event.created_at.strftime("%H:%M"), "value": 1})

    return {
        "status": status_counts,
        "dispatchers": dispatcher_workload,
        "finance": finance,
        "activity": activity,
    }


def status_options():
    return ["Booked", "Assigned", "Loading", "In transit", "Delayed", "Delivered", "Cancelled"]


def record_order_event(order, actor, event_type, old_status, note):
    db.session.add(
        OrderEvent(
            order_id=order.id,
            actor=actor,
            event_type=event_type,
            from_status=old_status,
            to_status=order.status,
            note=note,
        )
    )


def cargo_from_form(cargo=None):
    cargo = cargo or Cargo()
    cargo.reference = request.form["reference"].strip()
    cargo.title = request.form["title"].strip()
    cargo.origin = request.form["origin"].strip()
    cargo.destination = request.form["destination"].strip()
    cargo.weight_tons = float(request.form["weight_tons"])
    cargo.volume_m3 = float(request.form["volume_m3"])
    cargo.ready_date = request.form["ready_date"]
    cargo.price_eur = int(request.form["price_eur"]) if request.form.get("price_eur") else None
    cargo.status = request.form.get("status", "Open")
    cargo.notes = request.form.get("notes", "").strip()
    return cargo


def truck_from_form(truck=None):
    truck = truck or Truck()
    truck.carrier = request.form["carrier"].strip()
    truck.vehicle_type = request.form["vehicle_type"].strip()
    truck.origin = request.form["origin"].strip()
    truck.destination = request.form["destination"].strip()
    truck.capacity_tons = float(request.form["capacity_tons"])
    truck.available_date = request.form["available_date"]
    truck.contact = request.form["contact"].strip()
    truck.status = request.form.get("status", "Available")
    return truck


def order_from_form(order=None):
    order = order or TransportOrder()
    order.order_no = request.form["order_no"].strip()
    order.client = request.form["client"].strip()
    order.dispatcher = request.form["dispatcher"].strip()
    order.carrier = request.form["carrier"].strip()
    order.driver = request.form["driver"].strip()
    order.vehicle_plate = request.form["vehicle_plate"].strip()
    order.origin = request.form["origin"].strip()
    order.destination = request.form["destination"].strip()
    order.cargo = request.form["cargo"].strip()
    order.pickup_date = request.form["pickup_date"]
    order.delivery_date = request.form["delivery_date"]
    order.price_eur = int(request.form["price_eur"])
    order.margin_eur = int(request.form["margin_eur"])
    order.status = request.form.get("status", "Booked")
    order.priority = request.form.get("priority", "Normal")
    order.eta = request.form.get("eta", "").strip() or "On schedule"
    order.issue = request.form.get("issue", "").strip()
    return order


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
        metrics=order_metrics(),
        recent_events=OrderEvent.query.order_by(OrderEvent.created_at.desc()).limit(4).all(),
    )


@app.route("/operations")
def operations():
    query = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    orders_query = TransportOrder.query
    if query:
        orders_query = orders_query.filter(
            or_(
                TransportOrder.order_no.ilike(f"%{query}%"),
                TransportOrder.client.ilike(f"%{query}%"),
                TransportOrder.dispatcher.ilike(f"%{query}%"),
                TransportOrder.origin.ilike(f"%{query}%"),
                TransportOrder.destination.ilike(f"%{query}%"),
                TransportOrder.carrier.ilike(f"%{query}%"),
            )
        )
    if status:
        orders_query = orders_query.filter_by(status=status)

    orders = orders_query.order_by(TransportOrder.updated_at.desc()).all()
    return render_template("operations.html", orders=orders, search=query, selected_status=status, statuses=status_options(), metrics=order_metrics())


@app.route("/dispatcher")
def dispatcher_workspace():
    orders = TransportOrder.query.order_by(TransportOrder.priority.desc(), TransportOrder.updated_at.desc()).all()
    return render_template("dispatcher.html", orders=orders, statuses=status_options(), metrics=order_metrics())


@app.route("/client")
def client_portal():
    client = request.args.get("client", "Nord Market").strip()
    clients = [row[0] for row in db.session.query(TransportOrder.client).distinct().order_by(TransportOrder.client).all()]
    orders = TransportOrder.query.filter_by(client=client).order_by(TransportOrder.updated_at.desc()).all()
    return render_template("client.html", client=client, clients=clients, orders=orders)


@app.route("/manager")
def manager_report():
    orders = TransportOrder.query.order_by(TransportOrder.updated_at.desc()).all()
    events = OrderEvent.query.order_by(OrderEvent.created_at.desc()).limit(10).all()
    return render_template(
        "manager.html",
        metrics=order_metrics(),
        orders=orders,
        events=events,
        charts=manager_chart_data(orders, events),
    )


@app.route("/orders/<int:order_id>", methods=["GET", "POST"])
def order_detail(order_id):
    order = TransportOrder.query.get_or_404(order_id)
    if request.method == "POST":
        old_status = order.status
        order.status = request.form["status"]
        order.eta = request.form.get("eta", "").strip() or order.eta
        order.issue = request.form.get("issue", "").strip()
        actor = request.form.get("actor", "Dispatcher").strip()
        note = request.form.get("note", "").strip() or f"Order changed to {order.status}."
        record_order_event(order, actor, "Manual update", old_status, note)
        db.session.commit()
        flash(f"{order.order_no} updated.")
        return redirect(url_for("order_detail", order_id=order.id))

    return render_template("order_detail.html", order=order, statuses=status_options())


@app.route("/api/orders/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id):
    order = TransportOrder.query.get_or_404(order_id)
    data = request.get_json(silent=True) or {}
    old_status = order.status
    order.status = data.get("status", order.status)
    order.eta = data.get("eta", order.eta)
    order.issue = data.get("issue", order.issue)
    record_order_event(order, data.get("actor", "Dispatcher"), "Live status update", old_status, data.get("note", "Quick status change."))
    db.session.commit()
    return jsonify({"ok": True, "status": order.status, "metrics": order_metrics()})


@app.route("/api/report")
def api_report():
    events = OrderEvent.query.order_by(OrderEvent.created_at.desc()).limit(12).all()
    orders = TransportOrder.query.order_by(TransportOrder.updated_at.desc()).all()
    return jsonify(
        {
            "metrics": order_metrics(),
            "charts": manager_chart_data(orders, events),
            "events": [
                {
                    "order": event.order.order_no,
                    "client": event.order.client,
                    "actor": event.actor,
                    "type": event.event_type,
                    "from": event.from_status,
                    "to": event.to_status,
                    "note": event.note,
                    "created_at": event.created_at.strftime("%H:%M:%S"),
                }
                for event in events
            ],
            "orders": [
                {
                    "id": order.id,
                    "order_no": order.order_no,
                    "client": order.client,
                    "lane": order.lane,
                    "status": order.status,
                    "eta": order.eta,
                    "issue": order.issue,
                    "margin": order.margin_eur,
                }
                for order in orders
            ],
        }
    )


@app.route("/admin")
def admin_console():
    return render_template(
        "admin.html",
        orders=TransportOrder.query.order_by(TransportOrder.updated_at.desc()).all(),
        cargo=Cargo.query.order_by(Cargo.id.desc()).all(),
        trucks=Truck.query.order_by(Truck.id.desc()).all(),
        events=OrderEvent.query.order_by(OrderEvent.created_at.desc()).limit(8).all(),
        metrics=order_metrics(),
    )


@app.route("/admin/orders/new", methods=["GET", "POST"])
def admin_new_order():
    if request.method == "POST":
        order = order_from_form()
        db.session.add(order)
        try:
            db.session.flush()
            record_order_event(order, "Admin console", "Order created", "", f"{order.order_no} created.")
            db.session.commit()
            flash("Order created.")
            return redirect(url_for("admin_console"))
        except IntegrityError:
            db.session.rollback()
            flash("Order number already exists.")

    return render_template("admin_order_form.html", order=None, statuses=status_options(), priorities=["Low", "Normal", "High", "Critical"])


@app.route("/admin/orders/<int:order_id>/edit", methods=["GET", "POST"])
def admin_edit_order(order_id):
    order = TransportOrder.query.get_or_404(order_id)
    if request.method == "POST":
        old_status = order.status
        order_from_form(order)
        try:
            record_order_event(order, "Admin console", "Admin edit", old_status, request.form.get("admin_note", "Order edited from admin console.").strip())
            db.session.commit()
            flash("Order updated.")
            return redirect(url_for("admin_console"))
        except IntegrityError:
            db.session.rollback()
            flash("Order number already exists.")

    return render_template("admin_order_form.html", order=order, statuses=status_options(), priorities=["Low", "Normal", "High", "Critical"])


@app.route("/admin/orders/<int:order_id>/delete", methods=["POST"])
def admin_delete_order(order_id):
    order = TransportOrder.query.get_or_404(order_id)
    OrderEvent.query.filter_by(order_id=order.id).delete()
    db.session.delete(order)
    db.session.commit()
    flash("Order deleted.")
    return redirect(url_for("admin_console"))


@app.route("/admin/cargo/new", methods=["GET", "POST"])
def admin_new_cargo():
    if request.method == "POST":
        db.session.add(cargo_from_form())
        db.session.commit()
        flash("Cargo created.")
        return redirect(url_for("admin_console"))

    return render_template("admin_cargo_form.html", item=None, statuses=["Open", "Quoted", "Assigned", "Closed", "Cancelled"])


@app.route("/admin/cargo/<int:cargo_id>/edit", methods=["GET", "POST"])
def admin_edit_cargo(cargo_id):
    cargo = Cargo.query.get_or_404(cargo_id)
    if request.method == "POST":
        cargo_from_form(cargo)
        db.session.commit()
        flash("Cargo updated.")
        return redirect(url_for("admin_console"))

    return render_template("admin_cargo_form.html", item=cargo, statuses=["Open", "Quoted", "Assigned", "Closed", "Cancelled"])


@app.route("/admin/cargo/<int:cargo_id>/delete", methods=["POST"])
def admin_delete_cargo(cargo_id):
    cargo = Cargo.query.get_or_404(cargo_id)
    db.session.delete(cargo)
    db.session.commit()
    flash("Cargo deleted.")
    return redirect(url_for("admin_console"))


@app.route("/admin/trucks/new", methods=["GET", "POST"])
def admin_new_truck():
    if request.method == "POST":
        db.session.add(truck_from_form())
        db.session.commit()
        flash("Truck created.")
        return redirect(url_for("admin_console"))

    return render_template("admin_truck_form.html", item=None, statuses=["Available", "Booked", "Inactive", "Maintenance"])


@app.route("/admin/trucks/<int:truck_id>/edit", methods=["GET", "POST"])
def admin_edit_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    if request.method == "POST":
        truck_from_form(truck)
        db.session.commit()
        flash("Truck updated.")
        return redirect(url_for("admin_console"))

    return render_template("admin_truck_form.html", item=truck, statuses=["Available", "Booked", "Inactive", "Maintenance"])


@app.route("/admin/trucks/<int:truck_id>/delete", methods=["POST"])
def admin_delete_truck(truck_id):
    truck = Truck.query.get_or_404(truck_id)
    db.session.delete(truck)
    db.session.commit()
    flash("Truck deleted.")
    return redirect(url_for("admin_console"))


@app.route("/admin/reset-demo", methods=["POST"])
def admin_reset_demo():
    OrderEvent.query.delete()
    TransportOrder.query.delete()
    Cargo.query.delete()
    Truck.query.delete()
    db.session.commit()
    seed_demo_data()
    flash("Demo data reset.")
    return redirect(url_for("admin_console"))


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
        db.session.add(cargo_from_form())
        db.session.commit()
        flash("Cargo request published.")
        return redirect(url_for("cargo_board"))

    return render_template("cargo_form.html")


@app.route("/trucks/new", methods=["GET", "POST"])
def new_truck():
    if request.method == "POST":
        db.session.add(truck_from_form())
        db.session.commit()
        flash("Truck offer published.")
        return redirect(url_for("truck_board"))

    return render_template("truck_form.html")


@app.route("/matches")
def matches():
    return render_template("matches.html", matches=build_matches())


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
