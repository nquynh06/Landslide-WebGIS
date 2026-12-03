from sqlalchemy import text


def test_study_outline_removes_internal_borders_and_preserves_holes(client, db):
    db.execute(text("DELETE FROM districts_4_provinces"))
    db.execute(text('''
        INSERT INTO districts_4_provinces(id, geom, "Province") VALUES
        (-7101, ST_GeomFromText('POLYGON((500000 2300000,502000 2300000,502000 2302000,500000 2302000,500000 2300000),
            (500500 2300500,500500 2301000,501000 2301000,501000 2300500,500500 2300500))',32648), 'A'),
        (-7102, ST_GeomFromText('POLYGON((502000 2300000,504000 2300000,504000 2302000,502000 2302000,502000 2300000))',32648), 'B')
    '''))
    before = db.scalar(text("SELECT md5(string_agg(ST_AsEWKT(geom),'' ORDER BY id)) FROM districts_4_provinces"))
    response = client.get("/api/v1/boundaries/study-area")
    assert response.status_code == 200, response.text
    feature, = response.json()["features"]
    geometry = feature["geometry"]
    assert geometry["type"] == "MultiPolygon"
    assert len(geometry["coordinates"]) == 1
    assert len(geometry["coordinates"][0]) == 2  # exterior and retained hole
    longitude, latitude = geometry["coordinates"][0][0][0]
    assert 100 < longitude < 110 and 15 < latitude < 25
    assert db.scalar(text("SELECT md5(string_agg(ST_AsEWKT(geom),'' ORDER BY id)) FROM districts_4_provinces")) == before
    db.execute(text("DELETE FROM districts_4_provinces"))
    assert client.get("/api/v1/boundaries/study-area").json()["features"] == []


def test_lithology_map_has_geometry_and_surface_classification(client, db):
    db.execute(text("DELETE FROM lithology_4provinces"))
    db.execute(text('''
        INSERT INTO lithology_4provinces(id,geom,"Litho",xx,litho_id)
        VALUES (-7201, ST_Multi(ST_MakeEnvelope(500000,2300000,501000,2301000,32648)), 'pa____','pa',8)
    '''))
    response = client.get("/api/v1/boundaries/lithology")
    assert response.status_code == 200, response.text
    feature, = response.json()["features"]
    assert feature["properties"] == {"litho_id": 8, "litho": "pa____", "xx": "pa"}
    assert feature["geometry"]["type"] == "MultiPolygon"
    assert "depth" not in feature["properties"]
    db.execute(text("DELETE FROM lithology_4provinces"))
    assert client.get("/api/v1/boundaries/lithology").json()["features"] == []
