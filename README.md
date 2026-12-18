# Sistema de Gestión de Minimercado — Backend REST (Grupo 03)

Backend REST desarrollado en **Spring Boot 3 (Java 21)** aplicando **Arquitectura en Capas** (`Modelo -> Repositorio -> Servicio -> Controlador`), persistencia relacional en **PostgreSQL (3FN)** y documentación interactiva con **Swagger / OpenAPI 3**, conforme a la **SRS (T02.01)**, la **SDD (T02.02)** y la **Tarea T02.03** de la asignatura Ingeniería de Software — **Universidad Politécnica Salesiana (Ecuador)**.

---

## Integrantes — Grupo 03

| Integrante | Rol / Módulo Asignado | Tareas (Issues) |
| :--- | :--- | :--- |
| **Ortega Constante Emily Mabel** | **Persona 1**: Arquitectura Base, Seguridad, Auditoría y Parámetros (`roles`, `usuarios`, `auditoria_logs`, `configuracion_general`) | Tareas 1 – 5 |
| **Delgado Salgado Dilan Andres** | **Persona 2**: Catálogo, Inventario y Kardex (`categorias`, `productos`, `movimientos_kardex`) | Tareas 6 – 10 |
| **Espinosa Huanca Marco Antonio** | **Persona 3**: Proveedores y Órdenes de Compra / Recepción (`proveedores`, `ordenes_compra`, `detalle_orden_compra`) | Tareas 11 – 15 |
| **Coronel Quilachamin Carlos Alejandro** | **Persona 4**: Ventas POS, Promociones y Facturación (`ventas`, `detalle_ventas`) | Tareas 16 – 20 |
| **Pilatuña Roldan Carlos Jose** | **Persona 5**: Control de Caja, Clientes y Reportes (`cajas_turno`, `pagos`, `clientes`, `ReporteService`) | Tareas 21 – 25 |

---

## Arquitectura del Sistema (SDD T02.02 — DA-01, DA-02, DA-03)

El sistema implementa un **Monolito Modular en Capas** alineado con la Figura 1 de T02.03:

~~~~text
ec.edu.ups.minimercado
├── config/       → Swagger/OpenAPI, Spring Security (RBAC + BCrypt + JWT 15 min), GlobalExceptionHandler, DataInitializer
├── response/     → Clases estándar ResponseRest<T> y ErrorRest
├── exception/    → Excepciones de negocio, recurso no encontrado y no autorizado
├── util/         → IdentificacionValidator (Cédula ecuatoriana 10 dígitos y RUC 13 dígitos)
├── model/        → Entidades JPA (@Entity, @Table) mapeadas al ERD en 3FN
├── dto/          → Objetos de transferencia y validación (@Valid)
├── repository/   → Interfaces JpaRepository / CrudRepository
├── service/      → Interfaces XxxService + implementaciones @Service (lógica de negocio y transacciones ACID)
└── controller/   → Controladores @RestController que devuelven ResponseEntity<ResponseRest<...>>
~~~~

### Decisiones Arquitectónicas Aplicadas
- **DA-01**: Monolito modular en capas sobre base de datos relacional única (PostgreSQL en 3FN, ver `docs/schema.sql`).
- **DA-02**: Transacciones ACID (`@Transactional`) garantizando consistencia de datos y rollback automático ante fallos.
- **DA-03**: Seguridad RBAC centralizada en backend, contraseñas cifradas con **BCrypt**, bloqueo automático tras **3 intentos fallidos**, expiración/inactividad de sesión a los **15 minutos** y **bitácora de auditoría inmutable**.

---

## Servicios Implementados — Persona 1 (Módulo de Configuración y Seguridad)

| RF / RNF | Endpoint | Método | Descripción |
| :--- | :--- | :---: | :--- |
| **RF-01.01** | `/api/roles` | `GET`, `POST` | Listar y crear perfiles con permisos granulares por módulo |
| **RF-01.01** | `/api/roles/{id}` | `GET`, `PUT` | Consultar y editar rol |
| **RF-01.01** | `/api/roles/{id}/permisos` | `PATCH` | Actualizar permisos (`lectura`, `creacion`, `modificacion`, `anulacion`) |
| **RF-01.01** | `/api/roles/{id}/estado` | `PATCH` | Activar / desactivar rol (borrado lógico) |
| **RF-01.02, RNF-02** | `/api/usuarios` | `GET`, `POST` | Listar y registrar usuarios (valida cédula 10 dígitos y cifra con BCrypt) |
| **RF-01.02** | `/api/usuarios/{id}` | `GET`, `PUT` | Consultar y editar usuario |
| **RF-01.02** | `/api/usuarios/{id}/estado` | `PATCH` | Activar / inactivar cuenta |
| **RF-01.03** | `/api/usuarios/{id}/desbloquear` | `PATCH` | Desbloquear cuenta bloqueada por intentos fallidos |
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

## Cómo Ejecutar el Proyecto

### Requisitos previos
- **Java 21+** (probado con JDK 21 y JDK 25)
- **PostgreSQL 14+** (opcional si usas el perfil `h2` en memoria para pruebas rápidas)

### Opción A: Con PostgreSQL (producción / entorno del grupo)
1. Crear la base de datos en PostgreSQL:

~~~~sql
CREATE DATABASE minimercado_db;
~~~~

   *(Opcionalmente puedes ejecutar `docs/schema.sql` para crear el esquema completo del ERD).*
2. Configurar credenciales mediante variables de entorno o en `src/main/resources/application.properties`:

~~~~powershell
$env:DB_URL="jdbc:postgresql://localhost:5432/minimercado_db"
$env:DB_USERNAME="postgres"
$env:DB_PASSWORD="tu_password"
.\mvnw.cmd spring-boot:run
~~~~

### Opción B: Modo rápido local con H2 en memoria (sin configurar PostgreSQL)

~~~~powershell
.\mvnw.cmd spring-boot:run "-Dspring-boot.run.profiles=h2"
~~~~

### Acceso a Swagger UI y credenciales iniciales
- **Swagger UI**: `http://localhost:8080/swagger-ui.html`
- **OpenAPI JSON**: `http://localhost:8080/v3/api-docs`
- **Usuario Administrador inicial (semilla)**:
  - `username`: `admin`
  - `password`: `Admin2026`
- Para probar endpoints protegidos en Swagger: ejecuta `POST /api/auth/login`, copia el campo `token` y pégalo en el botón **Authorize** (arriba a la derecha).

### Ejecutar pruebas automatizadas

~~~~powershell
.\mvnw.cmd test
~~~~

---

## Flujo de Trabajo Colaborativo en GitHub

Para cumplir con la trazabilidad exigida en la rúbrica de T02.03:
1. Cada integrante debe trabajar en **su propia rama** creada desde `main`:
   - `feature/persona1-base-seguridad`
   - `feature/persona2-catalogo-inventario`
   - `feature/persona3-proveedores-compras`
   - `feature/persona4-ventas-pos`
   - `feature/persona5-caja-clientes-reportes`
2. **Cada integrante debe subir únicamente sus propios commits desde su cuenta personal de GitHub**, referenciando su Issue (ej. `feat(caja): apertura de turno y saldo en tiempo real #21`).
3. El listado completo de los **25 Issues** (referencia en [`docs/GITHUB_ISSUES.md`](docs/GITHUB_ISSUES.md)) debe crearse y asignarse en la pestaña **Issues** de GitHub, enlazando cada PR/commit a su número real.
