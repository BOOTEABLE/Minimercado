# Sistema de Gestión de Minimercado — Backend REST (Grupo 03)

Backend REST desarrollado en **Python (FastAPI + SQLAlchemy)** aplicando **Arquitectura en Capas** (`Modelo -> Repositorio -> Servicio -> Controlador`), persistencia relacional en **PostgreSQL (3FN)** (con soporte automático a **SQLite** para pruebas locales) y documentación interactiva con **Swagger / OpenAPI 3**, conforme a la **SRS (T02.01)**, la **SDD (T02.02)** y la **Tarea T02.03** de Ingeniería de Software — **Universidad Politécnica Salesiana (Ecuador)** .

---

## Integrantes — Grupo 03

| Integrante | Rol / Módulo Asignado | Tareas (Issues) |
| :--- | :--- | :--- |
| **Ortega Constante Emily Mabel** | **Persona 1**: Arquitectura Base, Seguridad, Auditoría y Parámetros (`roles`, `usuarios`, `auditoria_logs`, `configuracion_general`) | Tareas 1 – 5 |
| **Delgado Salgado Dilan Andres** | **Persona 2**: Catálogo, Inventario y Kardex (`categorias`, `productos`, `movimientos_kardex`) | Tareas 6 – 10 |
| **Coronel Quilachamin Carlos Alejandro** | **Persona 3**: Proveedores y Órdenes de Compra / Recepción (`proveedores`, `ordenes_compra`, `detalle_orden_compra`) | Tareas 11 – 15 |
| **Espinosa Huanca Marco Antonio** | **Persona 4**: Ventas POS, Promociones y Facturación (`ventas`, `detalle_ventas`) | Tareas 16 – 20 |
| **Pilatuña Roldan Carlos Jose** | **Persona 5**: Control de Caja, Clientes y Reportes (`cajas_turno`, `pagos`, `clientes`, `ReporteService`) | Tareas 21 – 25 |

---

## Arquitectura del Sistema (SDD T02.02 — DA-01, DA-02, DA-03)

```text
minimercado-backend/
├── app/
│   ├── main.py              → Aplicación FastAPI, Swagger (/docs), manejador global de excepciones y semilla
│   ├── config/              → settings.py, database.py (PostgreSQL/SQLite), security.py (BCrypt + JWT 15 min + RBAC), data_initializer.py
│   ├── response/            → Clases estándar ResponseRest[T] y ErrorRest (Figura 1 T02.03)
│   ├── exceptions/          → Excepciones tipadas (Business, NotFound, Unauthorized, Forbidden)
│   ├── utils/               → identificacion_validator.py (Cédula ecuatoriana 10 dígitos y RUC 13 dígitos)
│   ├── models/              → Modelos ORM SQLAlchemy mapeados al ERD en 3FN
│   ├── schemas/             → Esquemas Pydantic de entrada/salida y validación
│   ├── repositories/        → Capa de acceso a datos (consultas SQLAlchemy)
│   ├── services/            → Capa de lógica de negocio y auditoría automática
│   └── controllers/         → Routers FastAPI que devuelven ResponseRest[...]
├── docs/                    → schema.sql (DDL PostgreSQL 3FN), GITHUB_ISSUES.md, ANEXO_IA_PERSONA1.md
└── tests/                   → Pruebas unitarias y de integración con pytest
```

---

## Servicios Implementados — Persona 1

| RF / RNF | Endpoint | Método | Descripción |
| :--- | :--- | :---: | :--- |
| **RF-01.01** | `/api/roles` | `GET`, `POST` | Listar y crear perfiles con permisos granulares por módulo |
| **RF-01.01** | `/api/roles/{id_rol}` | `GET`, `PUT` | Consultar y editar rol |
| **RF-01.01** | `/api/roles/{id_rol}/permisos` | `PATCH` | Actualizar permisos (`lectura`, `creacion`, `modificacion`, `anulacion`) |
| **RF-01.01** | `/api/roles/{id_rol}/estado` | `PATCH` | Activar / desactivar rol (borrado lógico) |
| **RF-01.02, RNF-02** | `/api/usuarios` | `GET`, `POST` | Listar y registrar usuarios (valida cédula 10 dígitos y cifra con BCrypt) |
| **RF-01.02** | `/api/usuarios/{id_usuario}` | `GET`, `PUT` | Consultar y editar usuario |
| **RF-01.02** | `/api/usuarios/{id_usuario}/estado` | `PATCH` | Activar / inactivar cuenta |
| **RF-01.03** | `/api/usuarios/{id_usuario}/desbloquear` | `PATCH` | Desbloquear cuenta bloqueada por intentos fallidos |
| **RF-01.03, RNF-02** | `/api/auth/login` | `POST` | Login JWT (bloqueo al 3er intento fallido, sesión de 15 min) |
| **RF-01.03** | `/api/auth/me` | `GET` | Consultar sesión y permisos del usuario autenticado |
| **RF-01.03** | `/api/auth/logout` | `POST` | Revocar sesión activa |
| **RF-01.04** | `/api/auditoria` | `GET`, `POST` | Consultar y registrar eventos en bitácora inmutable |
| **RF-01.09** | `/api/configuracion/establecimiento` | `PUT` | Actualizar razón social, RUC (13 dígitos), dirección, teléfono, logo |
| **RF-01.10** | `/api/configuracion/impuestos` | `PUT` | Configurar moneda (USD) y tarifas IVA 15% / 0% |
| **RF-01.11** | `/api/configuracion/secuenciales` | `PUT` | Configurar secuenciales iniciales y textos de ticket |
| **RF-01.11** | `/api/configuracion/secuenciales/{tipo}/siguiente` | `POST` | Generar siguiente secuencial (`VENTA`, `ORDEN_COMPRA`, `CIERRE_CAJA`) |
| **RF-01.12** | `/api/configuracion/umbrales` | `PUT` | Configurar umbral global de stock bajo y días de alerta de caducidad |

---

## Servicios Implementados — Persona 3

| RF / RNF | Endpoint | Método | Descripción |
| :--- | :--- | :---: | :--- |
| **RF-02.01, RF-02.02** | `/api/proveedores` | `GET`, `POST` | Listar y registrar proveedores (valida RUC ecuatoriano de 13 dígitos y unicidad) |
| **RF-02.02, RF-02.03** | `/api/proveedores/{id_proveedor}` | `GET`, `PUT`, `DELETE` | Consultar, actualizar e inactivar lógicamente un proveedor |
| **RF-02.03** | `/api/proveedores/{id_proveedor}/estado` | `PATCH` | Activar / inactivar lógicamente un proveedor |
| **RF-02.04** | `/api/proveedores/{id_proveedor}/productos` | `GET`, `POST` | Listar y asociar productos a un proveedor con costo de referencia y plazo de entrega |
| **RF-02.04, RF-02.08** | `/api/proveedores/{id_proveedor}/productos/{id_producto}` | `PUT` | Actualizar costo de referencia y plazo de entrega registrando evolución histórica |
| **RF-02.08** | `/api/proveedores/{id_proveedor}/productos/{id_producto}/historial-costos` | `GET` | Consultar evolución histórica de costos unitarios por proveedor y producto |
| **RF-02.08** | `/api/proveedores/productos/{id_producto}/historial-costos` | `GET` | Comparar evolución histórica de costos de un producto entre proveedores |
| **RF-02.05, RF-02.07** | `/api/ordenes-compra` | `GET`, `POST` | Listar historial filtrable y crear orden de compra con secuencial y cálculo de subtotal, IVA (15%/0%) y total |
| **RF-02.07** | `/api/ordenes-compra/proveedor/{id_proveedor}` | `GET` | Consultar historial cronológico de órdenes de compra por proveedor |
| **RF-02.05** | `/api/ordenes-compra/{id_orden}` | `GET` | Obtener detalle completo de una orden de compra por ID |
| **RF-02.06** | `/api/ordenes-compra/{id_orden}/estado` | `PATCH` | Cambiar estado de orden validando máquina de estados (`Pendiente`, `Enviada`, `Recibida parcialmente`, `Recibida totalmente`, `Anulada`) |
| **RF-03.07, RF-03.08** | `/api/recepciones-compra` | `GET`, `POST` | Listar y registrar recepciones parciales/totales con lote, factura, caducidad, discrepancias e incremento de stock/Kardex |
| **RF-03.07** | `/api/recepciones-compra/orden/{id_orden}` | `GET` | Listar recepciones asociadas a una orden de compra |
| **RF-03.08** | `/api/recepciones-compra/kardex/{id_producto}` | `GET` | Consultar movimientos Kardex registrados para un producto |
| **RF-03.07** | `/api/recepciones-compra/{id_recepcion}` | `GET` | Obtener detalle de una recepción de compra por ID |

---

## Persona 4 — Ventas POS

- `GET /api/ventas/productos/buscar?codigo=...` o `?sku=...` o `?nombre=...` busca productos activos con stock disponible. Los códigos y SKU se comparan de forma exacta; nombre admite coincidencia parcial.
- `POST /api/ventas/carrito/calcular` calcula importes y valida precio/stock. `POST /api/ventas/carrito/anular-item` registra la retirada de una línea del carrito.
- `POST /api/ventas/confirmar` valida caja, precio y stock, y acepta opcionalmente una lista `pagos` que se registra en la misma transacción.
- `GET /api/ventas/{id_venta}/comprobante` devuelve JSON con importes en cadenas de dos decimales, apto para renderizar en papel térmico.
- Las promociones vigentes se aplican por menor `id_promocion` compatible y no se acumulan. Los descuentos manuales mayores al 15% requieren credenciales válidas de Administrador.

`Base.metadata.create_all()` no altera tablas SQLite existentes. Para aplicar las columnas nuevas en un entorno de desarrollo local, respalda y elimina `minimercado.db` antes de volver a iniciar la aplicación; no se elimina automáticamente ningún archivo de base de datos. En PostgreSQL, `docs/schema.sql` incluye las sentencias `ALTER TABLE` correspondientes.

## Cómo Ejecutar el Proyecto

### 1. Crear entorno virtual e instalar dependencias
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configurar base de datos (opcional)
- Por defecto funciona al instante con **SQLite local** (`minimercado.db`).
- Para usar **PostgreSQL** (ver `docs/schema.sql`), copia `.env.example` a `.env` y define:
  ```env
  DATABASE_URL=postgresql+psycopg2://postgres:TU_CLAVE@localhost:5432/minimercado_db
  ```

### 3. Levantar el servidor y abrir Swagger
```powershell
uvicorn app.main:app --reload
```
- **Swagger UI**: `http://127.0.0.1:8000/docs`
- **ReDoc**: `http://127.0.0.1:8000/redoc`
- **Usuario administrador inicial (semilla)**: `admin` / `Admin2026`
  - Ejecuta `POST /api/auth/login`, copia el `token` y pégalo en el botón **Authorize** de Swagger.

### 4. Ejecutar pruebas automatizadas
```powershell
pytest -v
```

---

## Flujo de Trabajo Colaborativo en GitHub

1. Cada integrante trabaja en su propia rama desde `main` (`feature/persona2-catalogo`, `feature/persona3-proveedores`, `feature/persona4-ventas`, `feature/persona5-caja-reportes`).
2. Cada integrante sube **únicamente sus propios commits** desde su cuenta personal referenciando su Issue.
3. El listado completo de los 25 Issues está en [`docs/GITHUB_ISSUES.md`](docs/GITHUB_ISSUES.md).
