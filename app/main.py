from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.config.data_initializer import seed_initial_data
from app.config.database import Base, SessionLocal, engine
from app.config.settings import settings
from app.controllers import (
    auditoria_controller,
    auth_controller,
    caja_controller,
    categoria_controller,
    cliente_controller,
    configuracion_controller,
    etiqueta_controller,
    inventario_controller,
    kardex_controller,
    orden_compra_controller,
    pago_controller,
    producto_controller,
    promociones_controller,
    proveedor_controller,
    proveedor_producto_controller,
    recepcion_compra_controller,
    reporte_controller,
    rol_controller,
    usuario_controller,
    venta_controller,
)
from app.exceptions.app_exceptions import AppException
from app.models import (  # noqa: F401
    auditoria_log,
    caja_turno,
    categoria,
    cliente,
    configuracion_general,
    detalle_venta,
    historial_precio_producto,
    movimiento_kardex,
    orden_compra,
    pago,
    producto,
    promocion,
    proveedor,
    proveedor_producto,
    recepcion_compra,
    rol,
    usuario,
    venta,
)
from app.response.error_rest import ErrorRest
from app.response.response_rest import ResponseRest


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Backend REST en Python (FastAPI) con arquitectura por capas "
        "(Modelo -> Repositorio -> Servicio -> Controlador), construido según SRS T02.01 y SDD T02.02. "
        "Universidad Politécnica Salesiana — Ecuador (Grupo 03)."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


@app.exception_handler(AppException)
async def app_exception_handler(_: Request, exc: AppException):
    body = ResponseRest.fail(exc.status_code, exc.message, exc.campo)
    return JSONResponse(status_code=exc.status_code, content=body.model_dump())


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError):
    errors = []
    for err in exc.errors():
        loc = err.get("loc", ())
        campo = str(loc[-1]) if loc else "request"
        errors.append(ErrorRest(codigo=400, mensaje=err.get("msg", "Error de validación"), campo=campo))
    body = ResponseRest.fail_list(errors)
    return JSONResponse(status_code=400, content=body.model_dump())


@app.exception_handler(Exception)
async def generic_exception_handler(_: Request, exc: Exception):
    body = ResponseRest.fail(500, f"Error interno del servidor: {exc}", "servidor")
    return JSONResponse(status_code=500, content=body.model_dump())


@app.get("/", tags=["Estado del Servicio"], summary="Verificar estado de la API")
def health_check():
    return ResponseRest.ok({"estado": "OK", "servicio": settings.app_name, "swagger": "/docs"})


# Persona 1 — Seguridad, Auditoría y Parámetros
app.include_router(rol_controller.router)
app.include_router(usuario_controller.router)
app.include_router(auth_controller.router)
app.include_router(auditoria_controller.router)
app.include_router(configuracion_controller.router)

# Persona 2 — Catálogo, Inventario y Kardex
app.include_router(categoria_controller.router)
app.include_router(producto_controller.router)
app.include_router(inventario_controller.router)
app.include_router(kardex_controller.router)
app.include_router(etiqueta_controller.router)

# Persona 3 — Proveedores y Órdenes de Compra / Recepción
app.include_router(proveedor_controller.router)
app.include_router(proveedor_producto_controller.router)
app.include_router(orden_compra_controller.router)
app.include_router(recepcion_compra_controller.router)

# Persona 4 — Ventas POS y Promociones
app.include_router(venta_controller.router)
app.include_router(promociones_controller.router)

# Persona 5 — Caja, Pagos, Clientes y Reportes
app.include_router(cliente_controller.router)
app.include_router(caja_controller.router)
app.include_router(pago_controller.router)
app.include_router(reporte_controller.router)
