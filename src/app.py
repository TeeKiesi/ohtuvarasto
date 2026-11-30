from flask import (
    Blueprint,
    Flask,
    current_app,
    redirect,
    render_template,
    request,
    url_for,
)
from varasto import Varasto


class WarehouseRepository:
    def __init__(self):
        self._warehouses = {}
        self._next_id = 1

    def create(self, nimi, tilavuus):
        warehouse_id = self._next_id
        self._next_id += 1
        self._warehouses[warehouse_id] = {
            "id": warehouse_id,
            "nimi": nimi,
            "varasto": Varasto(tilavuus),
        }
        return warehouse_id

    def all(self):
        return list(self._warehouses.values())

    def get(self, warehouse_id):
        return self._warehouses.get(warehouse_id)


def _parse_amount(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


routes = Blueprint("routes", __name__)


@routes.route("/")
def index():
    return render_template(
        "index.html", warehouses=current_app.repository.all()
    )


@routes.route("/warehouses", methods=["POST"])
def create_warehouse():
    nimi = request.form.get("nimi", "").strip()
    if nimi:
        tilavuus = _parse_amount(request.form.get("tilavuus"))
        current_app.repository.create(nimi, tilavuus)
    return redirect(url_for("routes.index"))


@routes.route("/warehouses/<int:warehouse_id>")
def warehouse(warehouse_id):
    item = current_app.repository.get(warehouse_id)
    if item is None:
        return "Varastoa ei löytynyt", 404
    return render_template("warehouse.html", warehouse=item)


@routes.route("/warehouses/<int:warehouse_id>/add", methods=["POST"])
def add_items(warehouse_id):
    item = current_app.repository.get(warehouse_id)
    if item is None:
        return "Varastoa ei löytynyt", 404
    maara = _parse_amount(request.form.get("maara"))
    item["varasto"].lisaa_varastoon(maara)
    return redirect(url_for("routes.warehouse", warehouse_id=warehouse_id))


@routes.route("/warehouses/<int:warehouse_id>/remove", methods=["POST"])
def remove_items(warehouse_id):
    item = current_app.repository.get(warehouse_id)
    if item is None:
        return "Varastoa ei löytynyt", 404
    maara = _parse_amount(request.form.get("maara"))
    item["varasto"].ota_varastosta(maara)
    return redirect(url_for("routes.warehouse", warehouse_id=warehouse_id))


def create_app():
    app = Flask(__name__)
    app.repository = WarehouseRepository()
    app.register_blueprint(routes)
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
