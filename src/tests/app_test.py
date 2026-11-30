import pytest
from app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app(database_path=tmp_path / "warehouses.sqlite3")
    application.config.update({"TESTING": True})
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def _create_warehouse(client, nimi, tilavuus):
    return client.post(
        "/warehouses",
        data={"nimi": nimi, "tilavuus": str(tilavuus)},
        follow_redirects=True,
    )


def test_etusivu_latautuu(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Varastoja ei ole vielä luotu" in response.get_data(as_text=True)


def test_varaston_luominen(client):
    response = _create_warehouse(client, "Mehuvarasto", 100)

    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Mehuvarasto" in text


def test_usean_varaston_luominen_eri_nimilla_ja_tilavuuksilla(
    client,
):
    _create_warehouse(client, "Mehuvarasto", 100)
    response = _create_warehouse(client, "Olutvarasto", 50.5)

    text = response.get_data(as_text=True)
    assert "Mehuvarasto" in text
    assert "Olutvarasto" in text
    assert "100" in text
    assert "50.5" in text


def test_varastolista_nayttaa_saldot(client, app):
    _create_warehouse(client, "Mehuvarasto", 100)
    repository = app.repository
    warehouse = repository.all()[0]
    warehouse["varasto"].lisaa_varastoon(12.5)

    response = client.get("/")
    text = response.get_data(as_text=True)

    assert "Mehuvarasto" in text
    assert "12.5" in text


def test_tavaran_lisaaminen_varastoon(client, app):
    _create_warehouse(client, "Mehuvarasto", 100)
    warehouse_id = app.repository.all()[0]["id"]

    response = client.post(
        f"/warehouses/{warehouse_id}/add",
        data={"maara": "25"},
        follow_redirects=True,
    )

    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "25.0" in text
    assert app.repository.get(warehouse_id)["varasto"].saldo == 25


def test_tavaran_ottaminen_varastosta(client, app):
    _create_warehouse(client, "Mehuvarasto", 100)
    warehouse_id = app.repository.all()[0]["id"]
    app.repository.get(warehouse_id)["varasto"].lisaa_varastoon(40)

    response = client.post(
        f"/warehouses/{warehouse_id}/remove",
        data={"maara": "15"},
        follow_redirects=True,
    )

    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "25.0" in text
    assert app.repository.get(warehouse_id)["varasto"].saldo == 25


def test_varastoa_ei_luoda_ilman_nimea(client, app):
    client.post(
        "/warehouses",
        data={"nimi": "  ", "tilavuus": "10"},
        follow_redirects=True,
    )

    assert app.repository.all() == []


def test_virheellinen_maara_ei_lisaa_mitaan(client, app):
    _create_warehouse(client, "Mehuvarasto", 100)
    warehouse_id = app.repository.all()[0]["id"]

    client.post(
        f"/warehouses/{warehouse_id}/add",
        data={"maara": "ei luku"},
        follow_redirects=True,
    )

    assert app.repository.get(warehouse_id)["varasto"].saldo == 0


def test_tuntematon_varasto_palauttaa_404(client):
    response = client.get("/warehouses/999")

    assert response.status_code == 404


def test_tuntemattomaan_varastoon_ei_lisata(client):
    response = client.post("/warehouses/999/add", data={"maara": "5"})

    assert response.status_code == 404


def test_tuntemattomasta_varastosta_ei_oteta(client):
    response = client.post("/warehouses/999/remove", data={"maara": "5"})

    assert response.status_code == 404


def test_varastot_sailyvat_sovelluksen_uudelleenkaynnistyessa(
    client, app, tmp_path
):
    _create_warehouse(client, "Mehuvarasto", 100)
    warehouse_id = app.repository.all()[0]["id"]
    client.post(f"/warehouses/{warehouse_id}/add", data={"maara": "25"})

    restarted_app = create_app(database_path=tmp_path / "warehouses.sqlite3")
    restarted_app.config.update({"TESTING": True})
    response = restarted_app.test_client().get("/")
    text = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "Mehuvarasto" in text
    assert "25.0" in text
