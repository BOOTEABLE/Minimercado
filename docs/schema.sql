-- =============================================================================
-- Script DDL PostgreSQL (3FN) — Sistema de Gestión de Minimercado (Grupo 03)
-- Basado en el Diagrama Entidad-Relación (ERD) de la SDD T02.02
-- =============================================================================

-- -----------------------------------------------------------------------------
-- MÓDULO 1 (PERSONA 1): Seguridad, Auditoría y Parámetros Generales
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roles (
    id_rol        SERIAL PRIMARY KEY,
    nombre        VARCHAR(40) NOT NULL UNIQUE,
    permisos_json JSONB       NOT NULL,
    activo        BOOLEAN     NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario        SERIAL PRIMARY KEY,
    id_rol            INT          NOT NULL REFERENCES roles(id_rol),
    cedula            CHAR(10)     NOT NULL UNIQUE,
    nombres_completos VARCHAR(120) NOT NULL,
    username          VARCHAR(40)  NOT NULL UNIQUE,
    password_hash     VARCHAR(120) NOT NULL,
    intentos_fallidos INT          NOT NULL DEFAULT 0,
    bloqueado         BOOLEAN      NOT NULL DEFAULT FALSE,
    estado            BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS auditoria_logs (
    id_log     BIGSERIAL PRIMARY KEY,
    id_usuario INT          REFERENCES usuarios(id_usuario),
    modulo     VARCHAR(40)  NOT NULL,
    accion     VARCHAR(120) NOT NULL,
    detalle    TEXT,
    fecha_hora TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS configuracion_general (
    id_config                SERIAL PRIMARY KEY,
    razon_social             VARCHAR(150)  NOT NULL,
    nombre_comercial         VARCHAR(150)  NOT NULL,
    ruc                      CHAR(13)      NOT NULL,
    direccion                VARCHAR(250)  NOT NULL,
    telefono                 VARCHAR(25)   NOT NULL,
    logo_url                 VARCHAR(300),
    moneda                   VARCHAR(10)   NOT NULL DEFAULT 'USD',
    decimales_moneda         INT           NOT NULL DEFAULT 2,
    iva_tarifa_general       DECIMAL(5, 2) NOT NULL DEFAULT 15.00,
    iva_tarifa_cero          DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
    secuencial_venta         BIGINT        NOT NULL DEFAULT 1,
    secuencial_orden_compra  BIGINT        NOT NULL DEFAULT 1,
    secuencial_cierre_caja   BIGINT        NOT NULL DEFAULT 1,
    ticket_encabezado        VARCHAR(250),
    ticket_pie_pagina        VARCHAR(250),
    umbral_stock_bajo_global INT           NOT NULL DEFAULT 10,
    dias_alerta_caducidad    INT           NOT NULL DEFAULT 15,
    actualizado_en           TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- -----------------------------------------------------------------------------
-- MÓDULO 2 (PERSONA 2): Catálogo, Inventario y Kardex
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categorias (
    id_categoria  SERIAL PRIMARY KEY,
    nombre        VARCHAR(60) NOT NULL UNIQUE,
    unidad_medida VARCHAR(20) NOT NULL,
    activo        BOOLEAN     NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS productos (
    id_producto   SERIAL PRIMARY KEY,
    id_categoria  INT           NOT NULL REFERENCES categorias(id_categoria),
    sku           VARCHAR(30)   NOT NULL UNIQUE,
    codigo_barras VARCHAR(13)   UNIQUE,
    nombre        VARCHAR(100)  NOT NULL,
    precio_costo  DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    pvp           DECIMAL(10,2) NOT NULL,
    iva_tarifa    DECIMAL(4, 2) NOT NULL DEFAULT 15.00,
    stock_actual  INT           NOT NULL DEFAULT 0 CHECK (stock_actual >= 0),
    stock_minimo  INT           NOT NULL DEFAULT 0 CHECK (stock_minimo >= 0),
    ubicacion     VARCHAR(80),
    activo        BOOLEAN       NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS movimientos_kardex (
    id_movimiento    BIGSERIAL PRIMARY KEY,
    id_producto      INT         NOT NULL REFERENCES productos(id_producto),
    id_usuario       INT         NOT NULL REFERENCES usuarios(id_usuario),
    tipo             VARCHAR(20) NOT NULL,
    cantidad         INT         NOT NULL CHECK (cantidad > 0),
    saldo_anterior   INT         NOT NULL CHECK (saldo_anterior >= 0),
    saldo_resultante INT         NOT NULL CHECK (saldo_resultante >= 0),
    motivo           VARCHAR(200),
    fecha_hora       TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS historial_precios_producto (
    id_historial_precio   SERIAL PRIMARY KEY,
    id_producto           INT           NOT NULL REFERENCES productos(id_producto),
    id_usuario            INT           NOT NULL REFERENCES usuarios(id_usuario),
    pvp_anterior          DECIMAL(10,2) NOT NULL,
    pvp_nuevo             DECIMAL(10,2) NOT NULL,
    iva_tarifa_anterior   DECIMAL(4,2)  NOT NULL,
    iva_tarifa_nueva      DECIMAL(4,2)  NOT NULL,
    fecha_hora            TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    disponible_reimpresion BOOLEAN      NOT NULL DEFAULT TRUE
);

-- -----------------------------------------------------------------------------
-- MÓDULO 3 (PERSONA 3): Proveedores y Órdenes de Compra
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS proveedores (
    id_proveedor   SERIAL PRIMARY KEY,
    ruc            CHAR(13)     NOT NULL UNIQUE,
    razon_social   VARCHAR(120) NOT NULL,
    condicion_pago VARCHAR(20)  NOT NULL,
    activo         BOOLEAN      NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS ordenes_compra (
    id_orden     SERIAL PRIMARY KEY,
    id_proveedor INT           NOT NULL REFERENCES proveedores(id_proveedor),
    id_usuario   INT           NOT NULL REFERENCES usuarios(id_usuario),
    secuencial   VARCHAR(25)   NOT NULL UNIQUE,
    estado       VARCHAR(25)   NOT NULL,
    total        DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    fecha_emision TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detalle_orden_compra (
    id_detalle_oc       SERIAL PRIMARY KEY,
    id_orden            INT           NOT NULL REFERENCES ordenes_compra(id_orden),
    id_producto         INT           NOT NULL REFERENCES productos(id_producto),
    cantidad_solicitada INT           NOT NULL CHECK (cantidad_solicitada > 0),
    precio_costo        DECIMAL(10,2) NOT NULL
);

-- -----------------------------------------------------------------------------
-- MÓDULO 4 (PERSONA 4): Ventas POS, Caja, Pagos y Clientes
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clientes (
    id_cliente       SERIAL PRIMARY KEY,
    identificacion   VARCHAR(13)  NOT NULL UNIQUE,
    nombres          VARCHAR(120) NOT NULL,
    consumidor_final BOOLEAN      NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS cajas_turno (
    id_turno       SERIAL PRIMARY KEY,
    id_usuario     INT           NOT NULL REFERENCES usuarios(id_usuario),
    terminal_pos   VARCHAR(20)   NOT NULL,
    base_inicial   DECIMAL(10,2) NOT NULL,
    saldo_esperado DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    estado         VARCHAR(20)   NOT NULL,
    fecha_apertura TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS promociones (
    id_promocion SERIAL PRIMARY KEY,
    nombre       VARCHAR(120)  NOT NULL,
    tipo         VARCHAR(20)   NOT NULL CHECK (tipo IN ('porcentaje', 'valor')),
    valor        DECIMAL(12,2) NOT NULL CHECK (valor > 0),
    alcance      VARCHAR(20)   NOT NULL CHECK (alcance IN ('producto', 'total')),
    id_producto  INT REFERENCES productos(id_producto),
    fecha_inicio DATE          NOT NULL,
    fecha_fin    DATE          NOT NULL,
    activa       BOOLEAN       NOT NULL DEFAULT TRUE,
    CHECK (fecha_fin >= fecha_inicio)
);

CREATE TABLE IF NOT EXISTS ventas (
    id_venta   SERIAL PRIMARY KEY,
    id_turno   INT           NOT NULL REFERENCES cajas_turno(id_turno),
    id_cliente INT           NOT NULL REFERENCES clientes(id_cliente),
    id_usuario INT           REFERENCES usuarios(id_usuario),
    id_autorizador INT       REFERENCES usuarios(id_usuario),
    num_ticket VARCHAR(25)   NOT NULL UNIQUE,
    subtotal   DECIMAL(10,2) NOT NULL,
    descuento  DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    iva_total  DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    base_iva_15 DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    base_iva_0 DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    total      DECIMAL(10,2) NOT NULL,
    estado     VARCHAR(20)   NOT NULL DEFAULT 'COMPLETADA' CHECK (estado IN ('COMPLETADA', 'ANULADA')),
    fecha_hora TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS detalle_ventas (
    id_detalle  SERIAL PRIMARY KEY,
    id_venta    INT           NOT NULL REFERENCES ventas(id_venta),
    id_producto INT           NOT NULL REFERENCES productos(id_producto),
    cantidad    INT           NOT NULL CHECK (cantidad > 0),
    precio_unit DECIMAL(10,2) NOT NULL,
    tarifa_iva  DECIMAL(5,2)  NOT NULL DEFAULT 0.00,
    descuento   DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    base_imponible DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    iva         DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    id_promocion INT REFERENCES promociones(id_promocion),
    nombre_producto VARCHAR(100) NOT NULL,
    sku_producto VARCHAR(30) NOT NULL,
    codigo_barras VARCHAR(13)
);

-- Las promociones activas se consideran entre fecha_inicio y fecha_fin (inclusive).
-- Prioridad: menor id_promocion vigente compatible; no se acumulan promociones.

-- Migración para bases PostgreSQL creadas con una versión anterior del esquema.
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS id_usuario INT REFERENCES usuarios(id_usuario);
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS id_autorizador INT REFERENCES usuarios(id_usuario);
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS base_iva_15 DECIMAL(10,2) NOT NULL DEFAULT 0.00;
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS base_iva_0 DECIMAL(10,2) NOT NULL DEFAULT 0.00;
ALTER TABLE ventas ADD COLUMN IF NOT EXISTS estado VARCHAR(20) NOT NULL DEFAULT 'COMPLETADA';
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS tarifa_iva DECIMAL(5,2) NOT NULL DEFAULT 0.00;
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS descuento DECIMAL(10,2) NOT NULL DEFAULT 0.00;
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS base_imponible DECIMAL(10,2) NOT NULL DEFAULT 0.00;
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS iva DECIMAL(10,2) NOT NULL DEFAULT 0.00;
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS id_promocion INT;
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS nombre_producto VARCHAR(100) NOT NULL DEFAULT '';
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS sku_producto VARCHAR(30) NOT NULL DEFAULT '';
ALTER TABLE detalle_ventas ADD COLUMN IF NOT EXISTS codigo_barras VARCHAR(13);

CREATE TABLE IF NOT EXISTS pagos (
    id_pago    SERIAL PRIMARY KEY,
    id_venta   INT           NOT NULL REFERENCES ventas(id_venta),
    medio_pago VARCHAR(20)   NOT NULL,
    monto      DECIMAL(10,2) NOT NULL,
    referencia VARCHAR(12)
);
