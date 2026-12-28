"""
Pruebas unitarias aisladas con pytest y unittest.mock para Persona 1
(Arquitectura Base, Seguridad, Roles, Usuarios, Login JWT, Auditoría y Parámetros Generales).
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from fastapi.security import HTTPAuthorizationCredentials

from app.config.security import (
    CurrentUser,
    SessionActivityService,
    crear_token_jwt,
    get_current_user,
    hash_password,
    require_admin,
    session_activity_service,
    verify_password,
)
from app.exceptions.app_exceptions import (
    BusinessException,
    ForbiddenException,
    ResourceNotFoundException,
    UnauthorizedException,
)
from app.models.configuracion_general import ConfiguracionGeneral
from app.models.rol import Rol
from app.models.usuario import Usuario
from app.schemas.auth_schema import LoginRequest
from app.schemas.configuracion_schema import (
    EstablecimientoRequest,
    ImpuestosRequest,
    SecuencialesRequest,
    UmbralesRequest,
)
from app.schemas.rol_schema import RolRequest
from app.schemas.usuario_schema import UsuarioCreateRequest, UsuarioUpdateRequest
from app.services.auditoria_service import AuditoriaService
from app.services.auth_service import AuthService
from app.services.configuracion_service import ConfiguracionService
from app.services.rol_service import RolService
from app.services.usuario_service import UsuarioService
from app.utils.identificacion_validator import es_cedula_valida, es_ruc_valido


# ==============================================================================
# 1. IdentificacionValidator (Cédula 10 dígitos y RUC 13 dígitos)
# ==============================================================================
class TestIdentificacionValidatorUnit:
    def test_cedula_valida_y_casos_borde(self):
        assert es_cedula_valida("1710034065") is True
        assert es_cedula_valida("0926687856") is True
        assert es_cedula_valida("3010034069") is False  # dígito verificador incorrecto con provincia 30
        assert es_cedula_valida("1760034065") is False  # tercer dígito > 5
        assert es_cedula_valida("0010034065") is False  # provincia 00 inválida

    def test_ruc_natural_publico_y_privado(self):
        assert es_ruc_valido("1710034065001") is True   # persona natural
        assert es_ruc_valido("1790016919001") is True   # sociedad privada (tercer dígito 9)
        assert es_ruc_valido("1760001550001") is True   # entidad pública (tercer dígito 6)
        assert es_ruc_valido("1760001550000") is False  # establecimiento 0000 inválido
        assert es_ruc_valido("1790016919000") is False  # establecimiento 000 inválido
        assert es_ruc_valido("1770016919001") is False  # tercer dígito 7 inválido
        assert es_ruc_valido("9990016919001") is False  # provincia 99 inválida


# ==============================================================================
# 2. Seguridad: BCrypt, JWT 15 min, SessionActivityService y RBAC
# ==============================================================================
class TestSecurityUnit:
    def test_bcrypt_hash_y_verificacion(self):
        hashed = hash_password("ClaveSegura2026")
        assert hashed != "ClaveSegura2026"
        assert hashed.startswith("$2")
        assert verify_password("ClaveSegura2026", hashed) is True
        assert verify_password("OtraClave99", hashed) is False
        assert verify_password("ClaveSegura2026", "hash-corrupto") is False

    def test_session_activity_timeout_exacto_15_minutos(self):
        svc = SessionActivityService(timeout_minutes=15)
        svc.registrar_sesion("jti-1")
        assert svc.validar_y_actualizar("jti-1") is True

        # Simular inactividad de 15 minutos exactos
        svc._sessions["jti-1"] = datetime.now(timezone.utc) - timedelta(minutes=15, seconds=1)
        assert svc.validar_y_actualizar("jti-1") is False
        assert "jti-1" not in svc._sessions

        # Revocación explícita (logout)
        svc.registrar_sesion("jti-2")
        svc.revocar_sesion("jti-2")
        assert svc.validar_y_actualizar("jti-2") is False

    def test_get_current_user_y_require_admin(self):
        with pytest.raises(UnauthorizedException):
            get_current_user(None)

        bad_creds = HTTPAuthorizationCredentials(scheme="Bearer", credentials="token.invalido.aqui")
        with pytest.raises(UnauthorizedException):
            get_current_user(bad_creds)

        token, jti, _ = crear_token_jwt(1, "admin", "Administrador")
        session_activity_service.registrar_sesion(jti)
        try:
            user = get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))
            assert user.id_usuario == 1
            assert user.username == "admin"
            assert require_admin(user).rol == "Administrador"

            cajero = CurrentUser(id_usuario=2, username="cajero1", rol="Cajero", jti="x")
            with pytest.raises(ForbiddenException):
                require_admin(cajero)
        finally:
            session_activity_service.revocar_sesion(jti)

        # Tras revocar sesión, el mismo token debe ser rechazado
        with pytest.raises(UnauthorizedException):
            get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))


# ==============================================================================
# 3. RolService (RF-01.01) con mocks de repositorio y auditoría
# ==============================================================================
class TestRolServiceUnit:
    def _build_service(self):
        svc = RolService(MagicMock())
        svc.repository = MagicMock()
        svc.auditoria = MagicMock()
        return svc

    def test_modelo_rol_asignar_y_validar_acceso(self):
        rol = Rol(nombre="Cajero", permisos_json={}, activo=True)
        rol.asignar_permiso("ventas", "creacion", True)
        assert rol.validar_acceso("ventas", "creacion") is True
        assert rol.validar_acceso("ventas", "anulacion") is False
        rol.activo = False
        assert rol.validar_acceso("ventas", "creacion") is False

    def test_crear_rol_exitoso_y_registra_auditoria(self):
        svc = self._build_service()
        svc.repository.find_by_nombre_ignore_case.return_value = None
        svc.repository.save.side_effect = lambda r: setattr(r, "id_rol", 4) or r

        req = RolRequest(
            nombre="  Supervisor  ",
            permisos_json={"ventas": {"lectura": True, "anulacion": True}},
            activo=True,
        )
        creado = svc.crear(req, id_usuario_actor=1)

        assert creado.id_rol == 4
        assert creado.nombre == "Supervisor"
        svc.repository.save.assert_called_once()
        svc.auditoria.registrar_evento.assert_called_once()
        assert svc.auditoria.registrar_evento.call_args.args[2] == "CREAR_ROL"

    def test_crear_rol_rechaza_duplicado_y_permisos_invalidos(self):
        svc = self._build_service()
        svc.repository.find_by_nombre_ignore_case.return_value = Rol(id_rol=1, nombre="Cajero")

        with pytest.raises(BusinessException) as exc:
            svc.crear(RolRequest(nombre="Cajero", permisos_json={"ventas": {"lectura": True}}), 1)
        assert exc.value.campo == "nombre"

        svc.repository.find_by_nombre_ignore_case.return_value = None
        with pytest.raises(BusinessException):
            svc.crear(RolRequest(nombre="Otro", permisos_json={"modulo_falso": {"lectura": True}}), 1)
        with pytest.raises(BusinessException):
            svc.crear(RolRequest(nombre="Otro", permisos_json={"ventas": {"borrar_todo": True}}), 1)
        with pytest.raises(BusinessException):
            svc.crear(RolRequest(nombre="Otro", permisos_json={}), 1)

    def test_cambiar_estado_impide_desactivar_administrador(self):
        svc = self._build_service()
        svc.repository.find_by_id.return_value = Rol(id_rol=1, nombre="Administrador", permisos_json={}, activo=True)

        with pytest.raises(BusinessException) as exc:
            svc.cambiar_estado(1, False, id_usuario_actor=1)
        assert exc.value.campo == "activo"
        svc.repository.save.assert_not_called()

    def test_actualizar_y_actualizar_permisos(self):
        svc = self._build_service()
        rol = Rol(id_rol=2, nombre="Cajero", permisos_json={"ventas": {"lectura": True}}, activo=True)
        svc.repository.find_by_id.return_value = rol
        svc.repository.find_by_nombre_ignore_case.return_value = None
        svc.repository.save.side_effect = lambda r: r

        actualizado = svc.actualizar(2, RolRequest(nombre="Cajero Senior", permisos_json={"ventas": {"lectura": True, "creacion": True}}), 1)
        assert actualizado.nombre == "Cajero Senior"

        actualizado = svc.actualizar_permisos(2, {"caja": {"lectura": True}}, 1)
        assert actualizado.permisos_json == {"caja": {"lectura": True}}

        svc.repository.find_by_id.return_value = None
        with pytest.raises(ResourceNotFoundException):
            svc.obtener_por_id(999)


# ==============================================================================
# 4. UsuarioService (RF-01.02, RNF-02) con mocks
# ==============================================================================
class TestUsuarioServiceUnit:
    def _build_service(self):
        svc = UsuarioService(MagicMock())
        svc.repository = MagicMock()
        svc.rol_repository = MagicMock()
        svc.auditoria = MagicMock()
        return svc

    def test_registrar_usuario_valida_cedula_y_cifra_password_bcrypt(self):
        svc = self._build_service()
        rol_cajero = Rol(id_rol=2, nombre="Cajero", permisos_json={}, activo=True)
        svc.repository.find_by_cedula.return_value = None
        svc.repository.find_by_username_ignore_case.return_value = None
        svc.rol_repository.find_by_id.return_value = rol_cajero

        def _fake_save(u):
            u.id_usuario = 10
            u.rol = rol_cajero
            return u

        svc.repository.save.side_effect = _fake_save

        req = UsuarioCreateRequest(
            id_rol=2,
            cedula="0926687856",
            nombres_completos="Emily Mabel Ortega Constante",
            username="eortega",
            password="Cajero2026",
        )
        resp = svc.registrar(req, id_usuario_actor=1)

        assert resp.id_usuario == 10
        assert resp.username == "eortega"
        assert resp.nombre_rol == "Cajero"

        # Verificar que el objeto persistido en repository.save() tenga hash BCrypt real
        usuario_guardado = svc.repository.save.call_args.args[0]
        assert usuario_guardado.password_hash != "Cajero2026"
        assert verify_password("Cajero2026", usuario_guardado.password_hash) is True
        svc.auditoria.registrar_evento.assert_called_once()

    def test_registrar_rechaza_cedula_invalida_duplicados_password_debil_y_rol_inactivo(self):
        svc = self._build_service()
        base = dict(id_rol=2, cedula="1710034064", nombres_completos="Test User", username="tuser", password="Password1")

        with pytest.raises(BusinessException) as e1:
            svc.registrar(UsuarioCreateRequest(**base), 1)
        assert e1.value.campo == "cedula"

        # Cédula duplicada
        svc.repository.find_by_cedula.return_value = Usuario(id_usuario=5)
        with pytest.raises(BusinessException) as e2:
            svc.registrar(UsuarioCreateRequest(**{**base, "cedula": "0926687856"}), 1)
        assert e2.value.campo == "cedula"

        # Username duplicado
        svc.repository.find_by_cedula.return_value = None
        svc.repository.find_by_username_ignore_case.return_value = Usuario(id_usuario=6)
        with pytest.raises(BusinessException) as e3:
            svc.registrar(UsuarioCreateRequest(**{**base, "cedula": "0926687856"}), 1)
        assert e3.value.campo == "username"

        # Contraseña solo letras (sin número)
        svc.repository.find_by_username_ignore_case.return_value = None
        with pytest.raises(BusinessException) as e4:
            svc.registrar(UsuarioCreateRequest(**{**base, "cedula": "0926687856", "password": "SoloLetras"}), 1)
        assert e4.value.campo == "password"

        # Rol inactivo
        svc.rol_repository.find_by_id.return_value = Rol(id_rol=2, nombre="Cajero", activo=False)
        with pytest.raises(BusinessException) as e5:
            svc.registrar(UsuarioCreateRequest(**{**base, "cedula": "0926687856"}), 1)
        assert e5.value.campo == "id_rol"

    def test_editar_cambiar_estado_y_desbloquear_cuenta(self):
        svc = self._build_service()
        rol = Rol(id_rol=2, nombre="Cajero", permisos_json={}, activo=True)
        usuario = Usuario(
            id_usuario=10,
            id_rol=2,
            cedula="0926687856",
            nombres_completos="Emily Ortega",
            username="eortega",
            password_hash=hash_password("ClaveOld1"),
            intentos_fallidos=3,
            bloqueado=True,
            estado=True,
        )
        usuario.rol = rol
        svc.repository.find_by_id.return_value = usuario
        svc.repository.find_by_cedula.return_value = usuario
        svc.repository.find_by_username_ignore_case.return_value = usuario
        svc.rol_repository.find_by_id.return_value = rol
        svc.repository.save.side_effect = lambda u: u

        editado = svc.editar(
            10,
            UsuarioUpdateRequest(
                id_rol=2,
                cedula="0926687856",
                nombres_completos="Emily Mabel Ortega",
                username="eortega",
                password="NuevaClave2026",
                estado=True,
            ),
            1,
        )
        assert editado.nombres_completos == "Emily Mabel Ortega"
        assert verify_password("NuevaClave2026", usuario.password_hash) is True

        desbloq = svc.desbloquear_cuenta(10, 1)
        assert desbloq.bloqueado is False
        assert desbloq.intentos_fallidos == 0

        inact = svc.cambiar_estado(10, False, 1)
        assert inact.estado is False


# ==============================================================================
# 5. AuthService (RF-01.03, RNF-02): bloqueo al 3er intento y JWT 15 min
# ==============================================================================
class TestAuthServiceUnit:
    def _build_service(self):
        svc = AuthService(MagicMock())
        svc.usuario_repository = MagicMock()
        svc.auditoria = MagicMock()
        return svc

    def _make_usuario(self, password="Admin2026", intentos=0, bloqueado=False, estado=True, rol_activo=True):
        rol = Rol(id_rol=1, nombre="Administrador", permisos_json={}, activo=rol_activo)
        u = Usuario(
            id_usuario=1,
            id_rol=1,
            cedula="1710034065",
            nombres_completos="Admin",
            username="admin",
            password_hash=hash_password(password),
            intentos_fallidos=intentos,
            bloqueado=bloqueado,
            estado=estado,
        )
        u.rol = rol
        return u

    def test_login_bloqueo_automatico_al_tercer_intento_fallido(self):
        svc = self._build_service()
        usuario = self._make_usuario(intentos=0, bloqueado=False)
        svc.usuario_repository.find_by_username_ignore_case.return_value = usuario

        # Intentos 1 y 2: incrementa contador sin bloquear
        for esperado in (1, 2):
            with pytest.raises(UnauthorizedException) as exc:
                svc.login(LoginRequest(username="admin", password="WrongPassword1"))
            assert exc.value.campo == "password"
            assert usuario.intentos_fallidos == esperado
            assert usuario.bloqueado is False

        # Intento 3: bloquea automáticamente y audita BLOQUEO_AUTOMATICO
        with pytest.raises(UnauthorizedException) as exc3:
            svc.login(LoginRequest(username="admin", password="WrongPassword1"))
        assert exc3.value.campo == "password"
        assert usuario.intentos_fallidos == 3
        assert usuario.bloqueado is True
        assert svc.usuario_repository.save.call_count == 3
        assert svc.auditoria.registrar_evento.call_args.args[2] == "BLOQUEO_AUTOMATICO"

        # Intento posterior incluso con contraseña correcta debe rechazarse por bloqueado
        with pytest.raises(UnauthorizedException) as exc4:
            svc.login(LoginRequest(username="admin", password="Admin2026"))
        assert exc4.value.campo == "bloqueado"

    def test_login_exitoso_reinicia_intentos_y_emite_jwt_15_min(self):
        svc = self._build_service()
        usuario = self._make_usuario(intentos=2, bloqueado=False)
        svc.usuario_repository.find_by_username_ignore_case.return_value = usuario

        resp = svc.login(LoginRequest(username="admin", password="Admin2026"))
        assert resp.expira_en_minutos == 15
        assert resp.tipo == "Bearer"
        assert usuario.intentos_fallidos == 0
        assert svc.auditoria.registrar_evento.call_args.args[2] == "LOGIN_EXITOSO"

    def test_login_usuario_inexistente_inactivo_y_logout(self):
        svc = self._build_service()
        svc.usuario_repository.find_by_username_ignore_case.return_value = None
        with pytest.raises(UnauthorizedException):
            svc.login(LoginRequest(username="fantasma", password="Password1"))
        assert svc.auditoria.registrar_evento.call_args.args[2] == "LOGIN_FALLIDO"

        svc.usuario_repository.find_by_username_ignore_case.return_value = self._make_usuario(estado=False)
        with pytest.raises(UnauthorizedException) as exc:
            svc.login(LoginRequest(username="admin", password="Admin2026"))
        assert exc.value.campo == "estado"

        # Logout revoca sesión y registra auditoría
        with patch.object(session_activity_service, "revocar_sesion") as mock_revocar:
            svc.logout(CurrentUser(id_usuario=1, username="admin", rol="Administrador", jti="jti-logout"))
            mock_revocar.assert_called_once_with("jti-logout")
            assert svc.auditoria.registrar_evento.call_args.args[2] == "LOGOUT"


# ==============================================================================
# 6. AuditoriaService (RF-01.04) y ConfiguracionService (RF-01.09–01.12)
# ==============================================================================
class TestAuditoriaYConfiguracionUnit:
    def test_auditoria_normaliza_modulo_y_accion(self):
        svc = AuditoriaService(MagicMock())
        svc.repository = MagicMock()
        svc.repository.save.side_effect = lambda log: log

        log = svc.registrar_evento(1, "  seguridad ", " login_exitoso ", "detalle")
        assert log.modulo == "SEGURIDAD"
        assert log.accion == "LOGIN_EXITOSO"
        assert log.id_usuario == 1
        assert log.fecha_hora is not None

    def test_configuracion_establecimiento_impuestos_secuenciales_y_umbrales(self):
        svc = ConfiguracionService(MagicMock())
        svc.repository = MagicMock()
        svc.auditoria = MagicMock()
        config = ConfiguracionGeneral(
            id_config=1,
            razon_social="BASE S.A.",
            nombre_comercial="Base",
            ruc="1790016919001",
            direccion="Quito",
            telefono="022555123",
            moneda="USD",
            decimales_moneda=2,
            iva_tarifa_general=Decimal("15.00"),
            iva_tarifa_cero=Decimal("0.00"),
            secuencial_venta=1,
            secuencial_orden_compra=1,
            secuencial_cierre_caja=1,
            umbral_stock_bajo_global=10,
            dias_alerta_caducidad=15,
        )
        svc.repository.find_first.return_value = config
        svc.repository.save.side_effect = lambda c: c

        # RUC inválido rechazado
        with pytest.raises(BusinessException) as exc:
            svc.actualizar_establecimiento(
                EstablecimientoRequest(
                    razon_social="Mini S.A.",
                    nombre_comercial="Mini",
                    ruc="1790016919000",
                    direccion="Quito",
                    telefono="022555123",
                ),
                1,
            )
        assert exc.value.campo == "ruc"

        # RUC válido aceptado
        act = svc.actualizar_establecimiento(
            EstablecimientoRequest(
                razon_social="Minimercado UPS S.A.",
                nombre_comercial="Minimercado UPS",
                ruc="1790016919001",
                direccion="Av. 12 de Octubre",
                telefono="022555123",
            ),
            1,
        )
        assert act.nombre_comercial == "Minimercado UPS"

        # Impuestos, secuenciales y umbrales
        svc.actualizar_impuestos(ImpuestosRequest(moneda="usd", decimales_moneda=2, iva_tarifa_general=Decimal("15.00"), iva_tarifa_cero=Decimal("0.00")), 1)
        assert config.moneda == "USD"

        svc.actualizar_secuenciales(SecuencialesRequest(secuencial_venta=5, secuencial_orden_compra=2, secuencial_cierre_caja=3), 1)
        assert svc.generar_siguiente_secuencial("VENTA") == "001-001-000000005"
        assert svc.generar_siguiente_secuencial("ORDEN_COMPRA") == "OC-0000002"
        assert svc.generar_siguiente_secuencial("CIERRE_CAJA") == "CC-0000003"

        with pytest.raises(BusinessException):
            svc.generar_siguiente_secuencial("TIPO_INVALIDO")

        svc.actualizar_umbrales(UmbralesRequest(umbral_stock_bajo_global=8, dias_alerta_caducidad=20), 1)
        assert config.umbral_stock_bajo_global == 8
        assert config.dias_alerta_caducidad == 20
