"""Reglas de negocio del informe de pruebas (RN-01 … RN-14) sin base de datos.

Cubren el mapeo de errores de SQL Server a códigos HTTP (RN-01 / RN-14), el
bloqueo por intentos fallidos (RN-06), las validaciones de inventario
perecedero (RN-08 / RN-09) y el motivo obligatorio del descarte (RN-12).

La verificación empírica completa —PEPS con tres lotes (RN-10) y despacho
atómico (RN-14)— se ejecutó contra una copia desechable de la base de datos
durante la auditoría; aquí queda la cobertura automatizable sin SQL Server.
"""

import pyodbc

from app.config.database import traducir_error_sql
from app.shared.security import crear_token, hash_password

USUARIO_DIRIGENTA = {
    "id_usuario": 1,
    "id_olla": 1,
    "nombre_completo": "Dirigenta de Prueba",
    "username": "dirigenta@ayni.org",
    "telefono": "987654321",
    "rol": "DIRIGENTA",
    "activo": True,
    "intentos_fallidos": 0,
    "bloqueado_hasta": None,
    "fecha_creacion": "2026-01-01T00:00:00",
    "codigo_unico": "AYNI-0001",
    "nombre_olla": "Olla de Prueba",
    "olla_activada": True,
}

TOKEN_DIRIGENTA = {"Authorization": f"Bearer {crear_token({'id_usuario': 1, 'rol': 'DIRIGENTA', 'id_olla': 1})}"}


def _error(*args) -> pyodbc.Error:
    """Réplica de la forma de `pyodbc.Error` que produce un THROW de SQL Server."""
    return pyodbc.Error(*args)


# ---------------------------------------------------------------------------
# Mapeo de errores de negocio (RN-01 / RN-14)
# ---------------------------------------------------------------------------

def test_rn01_stock_insuficiente_50005_es_400():
    """RN-01: una salida mayor al stock vigente responde 400 con el mensaje del SP."""
    error = _error(
        "42000",
        "50005",
        "[SQL Server]Stock vigente insuficiente para cubrir la salida solicitada. (50005)",
    )
    excepcion = traducir_error_sql(error)
    assert excepcion.status_code == 400
    assert excepcion.detail == "Stock vigente insuficiente para cubrir la salida solicitada."


def test_rn14_receta_inexistente_50009_es_400():
    """RN-14: el despacho atómico traduce sus errores de negocio a 400."""
    error = _error("42000", "50009", "[SQL Server]La receta seleccionada no existe o no está activa. (50009)")
    excepcion = traducir_error_sql(error)
    assert excepcion.status_code == 400
    assert excepcion.detail == "La receta seleccionada no existe o no está activa."


def test_errores_de_duplicado_50001_y_50010_son_409():
    """Los códigos de duplicado de los SPs responden 409 Conflict."""
    for numero, mensaje in (
        (50001, "El correo o usuario ya se encuentra registrado."),
        (50010, "Ya existe una olla común registrada con ese nombre en el distrito seleccionado."),
    ):
        error = _error("42000", str(numero), f"[SQL Server]{mensaje} ({numero})")
        excepcion = traducir_error_sql(error)
        assert excepcion.status_code == 409, f"El código {numero} debe responder 409"
        assert excepcion.detail == mensaje


def test_error_de_conexion_es_503_en_espanol():
    """Sin SQL Server la API responde 503 con instrucciones en español."""
    error = _error("08S01", "[Microsoft][ODBC Driver 18 for SQL Server]Communication link failure")
    excepcion = traducir_error_sql(error)
    assert excepcion.status_code == 503
    assert "SQL Server" in excepcion.detail


def test_clave_duplicada_2627_es_409():
    """Violación de clave única (2627) → 409 con mensaje en español."""
    error = _error("23000", "2627", "Violation of UNIQUE KEY constraint 'UQ_usuario'. Cannot insert duplicate key. (2627) (SQL)")
    excepcion = traducir_error_sql(error)
    assert excepcion.status_code == 409
    assert "duplicado" in excepcion.detail.lower()


# ---------------------------------------------------------------------------
# RN-06 · Bloqueo tras 5 intentos fallidos
# ---------------------------------------------------------------------------

def test_rn06_cuenta_bloqueada_responde_423(cliente, monkeypatch):
    """Una cuenta con bloqueo vigente no puede iniciar sesión (423 + minutos)."""
    credencial = {
        "id_usuario": 3,
        "password_hash": hash_password("ClaveCorrecta1"),
        "intentos_fallidos": 5,
        "bloqueado_hasta": "2026-11-29T12:00:00",
        "segundos_bloqueo": 900,
    }
    monkeypatch.setattr("app.modules.auth.repository.consultar_uno", lambda *args, **kwargs: credencial)

    respuesta = cliente.post("/api/auth/login", json={"username": "maria.condori@ayni.org", "password": "Cualquiera1"})
    assert respuesta.status_code == 423
    detalle = respuesta.json()["detail"]
    assert "bloqueada temporalmente" in detalle
    assert "15 minuto(s)" in detalle


def test_rn06_quinto_intento_fallido_bloquea_la_cuenta(cliente, monkeypatch):
    """El 5.º intento fallido devuelve 423 y anuncia el bloqueo de 15 minutos."""
    credencial = {
        "id_usuario": 3,
        "password_hash": hash_password("ClaveCorrecta1"),
        "intentos_fallidos": 4,
        "bloqueado_hasta": None,
        "segundos_bloqueo": 0,
    }
    monkeypatch.setattr("app.modules.auth.repository.consultar_uno", lambda *args, **kwargs: credencial)
    monkeypatch.setattr("app.modules.auth.repository.ejecutar_sp", lambda *args, **kwargs: {"intentos_fallidos": 5})

    respuesta = cliente.post("/api/auth/login", json={"username": "maria.condori@ayni.org", "password": "ClaveMala5"})
    assert respuesta.status_code == 423
    detalle = respuesta.json()["detail"]
    assert "Ha superado 5 intentos fallidos" in detalle
    assert "bloqueada por 15 minutos" in detalle


def test_rn06_intentos_previos_advertencia_en_espanol(cliente, monkeypatch):
    """Antes del bloqueo, cada fallo indica cuántos intentos quedan (401)."""
    credencial = {
        "id_usuario": 3,
        "password_hash": hash_password("ClaveCorrecta1"),
        "intentos_fallidos": 3,
        "bloqueado_hasta": None,
        "segundos_bloqueo": 0,
    }
    monkeypatch.setattr("app.modules.auth.repository.consultar_uno", lambda *args, **kwargs: credencial)
    monkeypatch.setattr("app.modules.auth.repository.ejecutar_sp", lambda *args, **kwargs: {"intentos_fallidos": 4})

    respuesta = cliente.post("/api/auth/login", json={"username": "maria.condori@ayni.org", "password": "ClaveMala4"})
    assert respuesta.status_code == 401
    assert "Le quedan 1 intento(s)" in respuesta.json()["detail"]


# ---------------------------------------------------------------------------
# RN-08 / RN-09 · Inventario perecedero
# ---------------------------------------------------------------------------

def _preparar_inventario_perecedero(monkeypatch):
    """Sesión de dirigenta válida + catálogo con Azúcar Rubia (perecedero)."""
    monkeypatch.setattr("app.shared.security.consultar_uno", lambda *args, **kwargs: USUARIO_DIRIGENTA)
    monkeypatch.setattr(
        "app.modules.inventario.repository.consultar_uno",
        lambda *args, **kwargs: {"nombre": "Azúcar Rubia", "unidad_base": "kg", "requiere_vencimiento": True},
    )


def test_rn08_entrada_perecedero_requiere_fecha(cliente, monkeypatch):
    """RN-08: un insumo con vencimiento no puede ingresar sin fecha."""
    _preparar_inventario_perecedero(monkeypatch)

    respuesta = cliente.post("/api/inventario/entrada", json={"id_insumo": 9, "cantidad": 5}, headers=TOKEN_DIRIGENTA)
    assert respuesta.status_code == 400
    assert "requiere fecha de vencimiento" in respuesta.json()["detail"]


def test_rn09_entrada_con_fecha_vencida_es_rechazada(cliente, monkeypatch):
    """RN-09: no se aceptan insumos con fecha de vencimiento pasada."""
    _preparar_inventario_perecedero(monkeypatch)

    respuesta = cliente.post(
        "/api/inventario/entrada",
        json={"id_insumo": 9, "cantidad": 5, "fecha_vencimiento": "2026-01-01"},
        headers=TOKEN_DIRIGENTA,
    )
    assert respuesta.status_code == 422
    assert "fecha de vencimiento pasada" in respuesta.json()["detail"]


# ---------------------------------------------------------------------------
# RN-12 · Descarte de lote con motivo obligatorio
# ---------------------------------------------------------------------------

def test_rn12_descarte_sin_motivo_es_rechazado(cliente, monkeypatch):
    """RN-12: el descarte exige motivo; sin él la API responde con error en español."""
    monkeypatch.setattr("app.shared.security.consultar_uno", lambda *args, **kwargs: USUARIO_DIRIGENTA)

    respuesta = cliente.post("/api/inventario/descartar", json={"id_lote": 7, "motivo": ""}, headers=TOKEN_DIRIGENTA)
    assert respuesta.status_code == 422
    assert "motivo" in respuesta.json()["detail"].lower()
