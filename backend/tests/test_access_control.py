"""
Control de acceso por propietario.

Un usuario autenticado no debe poder leer, analizar ni anotar imágenes de otro
usuario cambiando el ID de la URL. Si la imagen es ajena, la API responde 404,
igual que si no existiera, para no revelar qué IDs están en uso.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.annotation import Annotation
from app.models.image import Image

RECTANGULO = {
    "shape_type": "rectangle",
    "coordinates": {"x": 10, "y": 10, "width": 50, "height": 40},
    "label": "zona",
}


def _registrar(anon_client, email):
    resp = anon_client.post(
        "/auth/register",
        json={"email": email, "password": "testpass123", "full_name": email},
    )
    assert resp.status_code in (200, 201), resp.text
    datos = resp.json()
    cliente = TestClient(app)
    cliente.headers.update({"Authorization": f"Bearer {datos['access_token']}"})
    return cliente, datos["user"]["id"]


@pytest.fixture
def escenario(anon_client, test_db, tmp_path):
    """Dos usuarios; la imagen y su anotación pertenecen solo al propietario.

    El fichero existe en disco: así un 404 solo puede venir del control de
    propietario y no de que falte el archivo.
    """
    fichero = tmp_path / "privada.svs"
    fichero.write_bytes(b"no es una WSI real")
    propietario, id_propietario = _registrar(anon_client, "propietario@example.com")
    intruso, _ = _registrar(anon_client, "intruso@example.com")

    imagen = Image(
        filename="privada.svs",
        file_path=str(fichero),
        user_id=id_propietario,
        width=1000,
        height=800,
        level_count=1,
        downsamples=[1.0],
        properties={},
        file_size_mb=0.1,
    )
    test_db.add(imagen)
    test_db.commit()
    test_db.refresh(imagen)

    anotacion = Annotation(
        image_id=imagen.id,
        user_id=id_propietario,
        shape_type="rectangle",
        coordinates=RECTANGULO["coordinates"],
        label="zona",
    )
    test_db.add(anotacion)
    test_db.commit()
    test_db.refresh(anotacion)

    return {
        "propietario": propietario,
        "intruso": intruso,
        "image_id": imagen.id,
        "annotation_id": anotacion.id,
    }


ENDPOINTS_IMAGEN = [
    ("get", "/images/{i}"),
    ("delete", "/images/{i}"),
    ("get", "/images/{i}/dzi.dzi"),
    ("get", "/images/{i}/dzi_files/0/0_0.jpeg"),
    ("get", "/images/{i}/annotations"),
    ("get", "/images/{i}/export/coco"),
    ("get", "/images/{i}/tissue-mask"),
    ("get", "/images/{i}/tissue-mask/preview"),
    ("get", "/images/{i}/tissue-mask/stats"),
    ("post", "/images/{i}/analyze/tissue"),
    ("get", "/images/{i}/density-map"),
    ("get", "/images/{i}/density-map/stats"),
    ("post", "/images/{i}/analyze/density"),
    ("post", "/images/{i}/analyze"),
    ("get", "/images/{i}/analysis"),
    ("get", "/images/{i}/analytics"),
    ("get", "/images/{i}/ai-classification"),
    ("get", "/images/{i}/ai-classification/stats"),
    ("post", "/images/{i}/analyze/ai"),
]

ENDPOINTS_ANOTACION = [
    ("get", "/annotations/{a}/tissue-mask"),
    ("get", "/annotations/{a}/tissue-mask/stats"),
    ("post", "/annotations/{a}/analyze/tissue"),
    ("get", "/annotations/{a}/density-map"),
    ("get", "/annotations/{a}/density-map/stats"),
    ("post", "/annotations/{a}/analyze/density"),
    ("post", "/annotations/{a}/analyze"),
    ("get", "/annotations/{a}/analysis"),
    ("get", "/annotations/{a}/analytics"),
    ("get", "/annotations/{a}/ai-classification"),
    ("get", "/annotations/{a}/ai-classification/stats"),
    ("post", "/annotations/{a}/analyze/ai"),
]


@pytest.mark.parametrize("metodo,ruta", ENDPOINTS_IMAGEN)
def test_intruso_no_accede_a_imagen_ajena(escenario, metodo, ruta):
    url = ruta.format(i=escenario["image_id"])
    resp = getattr(escenario["intruso"], metodo)(url)
    assert resp.status_code == 404, f"{metodo.upper()} {url}: {resp.status_code}"


@pytest.mark.parametrize("metodo,ruta", ENDPOINTS_ANOTACION)
def test_intruso_no_accede_a_anotacion_de_imagen_ajena(escenario, metodo, ruta):
    url = ruta.format(a=escenario["annotation_id"])
    resp = getattr(escenario["intruso"], metodo)(url)
    assert resp.status_code == 404, f"{metodo.upper()} {url}: {resp.status_code}"


def test_imagen_ajena_sigue_existiendo(escenario, test_db):
    """El intento de borrado del intruso no elimina la imagen."""
    escenario["intruso"].delete(f"/images/{escenario['image_id']}")
    test_db.expire_all()
    assert test_db.get(Image, escenario["image_id"]) is not None


def test_intruso_no_puede_anotar_imagen_ajena(escenario):
    url = f"/images/{escenario['image_id']}/annotations"
    resp = escenario["intruso"].post(url, json=RECTANGULO)
    assert resp.status_code == 404


def test_intruso_no_puede_importar_coco_en_imagen_ajena(escenario):
    url = f"/images/{escenario['image_id']}/import/coco"
    coco = {"images": [], "categories": [], "annotations": []}
    resp = escenario["intruso"].post(url, json={"coco": coco})
    assert resp.status_code == 404


def test_intruso_no_puede_ejecutar_comando_sobre_imagen_ajena(escenario):
    resp = escenario["intruso"].post(
        "/commands/execute",
        json={"command_id": "detect-tissue", "params": {"image_id": escenario["image_id"]}},
    )
    assert resp.status_code == 404


def test_respuesta_identica_a_imagen_inexistente(escenario):
    """La imagen ajena no se distingue de una que no existe."""
    ajena = escenario["intruso"].get(f"/images/{escenario['image_id']}")
    inexistente = escenario["intruso"].get("/images/999999")
    assert ajena.status_code == inexistente.status_code == 404


def test_propietario_sigue_teniendo_acceso(escenario):
    propietario = escenario["propietario"]
    image_id = escenario["image_id"]

    assert propietario.get(f"/images/{image_id}").status_code == 200

    lista = propietario.get(f"/images/{image_id}/annotations")
    assert lista.status_code == 200
    assert lista.json()["total"] == 1

    nueva = propietario.post(f"/images/{image_id}/annotations", json=RECTANGULO)
    assert nueva.status_code == 201

    assert propietario.get(f"/images/{image_id}/export/coco").status_code == 200
