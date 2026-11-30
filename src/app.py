from contextlib import contextmanager
from pathlib import Path
import sqlite3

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
    def __init__(self, database_path):
        self._database_path = Path(database_path)
        self._warehouses = {}
        self._initialize_database()
        self._load_warehouses()

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self._database_path)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS warehouses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nimi TEXT NOT NULL,
                    tilavuus REAL NOT NULL,
                    saldo REAL NOT NULL
                )
                """
            )

    def _load_warehouses(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, nimi, tilavuus, saldo FROM warehouses ORDER BY id"
            ).fetchall()
        for warehouse_id, nimi, tilavuus, saldo in rows:
            self._warehouses[warehouse_id] = {
                "id": warehouse_id,
                "nimi": nimi,
                "varasto": Varasto(tilavuus, saldo),
            }

    def create(self, nimi, tilavuus):
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO warehouses (nimi, tilavuus, saldo) "
                "VALUES (?, ?, ?)",
                (nimi, tilavuus, 0.0),
            )
            warehouse_id = cursor.lastrowid
        self._warehouses[warehouse_id] = {
            "id": warehouse_id,
            "nimi": nimi,
            "varasto": Varasto(tilavuus),
        }
        return warehouse_id

    def save(self, warehouse_id):
        item = self._warehouses[warehouse_id]
        with self._connect() as connection:
            connection.execute(
                "UPDATE warehouses SET saldo = ? WHERE id = ?",
                (item["varasto"].saldo, warehouse_id),
            )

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
    current_app.repository.save(warehouse_id)
    return redirect(url_for("routes.warehouse", warehouse_id=warehouse_id))


@routes.route("/warehouses/<int:warehouse_id>/remove", methods=["POST"])
def remove_items(warehouse_id):
    item = current_app.repository.get(warehouse_id)
    if item is None:
        return "Varastoa ei löytynyt", 404
    maara = _parse_amount(request.form.get("maara"))
    item["varasto"].ota_varastosta(maara)
    current_app.repository.save(warehouse_id)
    return redirect(url_for("routes.warehouse", warehouse_id=warehouse_id))


def create_app(database_path=None):
    app = Flask(__name__)
    if database_path is None:
        database_path = (
            Path(__file__).resolve().parent.parent / "warehouses.sqlite3"
        )
    app.repository = WarehouseRepository(database_path)
    app.register_blueprint(routes)
    return app


if __name__ == "__main__":
    create_app().run(debug=True)
