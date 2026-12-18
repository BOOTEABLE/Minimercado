# Contenido listo para el Informe PDF — Tarea T02.03 (Python / FastAPI)

**Archivo PDF:** `T02_03_Grupo03_OrtegaEmily.pdf`
**Repositorio:** `https://github.com/BOOTEABLE/Minimercado.git`

## Conclusiones (200 palabras)

La construcción del backend del Sistema de Gestión de Minimercado permitió materializar de forma trazable los requerimientos de la SRS (T02.01) y las decisiones arquitectónicas de la SDD (T02.02). Aplicar una arquitectura en capas en Python con FastAPI (`Modelo -> Repositorio -> Servicio -> Controlador`) junto con las clases estándar `ResponseRest` y `ErrorRest` garantizó una separación clara de responsabilidades, bajo acoplamiento y respuestas uniformes ante errores de validación o negocio.

En el módulo base de seguridad y configuración se comprobó la importancia de centralizar el control de acceso basado en roles (RBAC), cifrar contraseñas con BCrypt, validar la cédula ecuatoriana de diez dígitos y el RUC de trece dígitos, bloquear cuentas tras tres intentos fallidos consecutivos, limitar sesiones a quince minutos y mantener una bitácora de auditoría inmutable. Asimismo, documentar los endpoints automáticamente con Swagger/OpenAPI facilitó la verificación inmediata de cada servicio sin depender de una interfaz gráfica.

Finalmente, organizar el trabajo en GitHub mediante Issues asignados y commits individuales demostró cómo el control de versiones aporta trazabilidad real en equipo, mientras que la revisión crítica del código apoyado por IA evitó acoplamientos indebidos y fortaleció nuestro criterio profesional como futuros ingenieros de software.
