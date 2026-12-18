# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 1 — Emily Ortega)

**Herramienta utilizada:** Google Antigravity (modelo Gemini).

**Prompt utilizado:**
> "Implementa el servicio de login en FastAPI (Python) con arquitectura por capas para el módulo de seguridad de un minimercado (RF-01.03, RNF-02) usando bcrypt, que bloquee la cuenta al 3er intento fallido y emita un JWT con expiración de 15 minutos."

**Respuesta obtenida:**
La IA generó un endpoint en FastAPI que consultaba la base de datos directamente desde el router, validaba la contraseña con `bcrypt` y devolvía un JWT de 15 minutos usando `HTTPException`, sin separar repositorio/servicio, sin registrar eventos en auditoría ni revocar sesiones al cerrar sesión.

**Revisión crítica (92 palabras):**
El código inicial incumplía la arquitectura por capas al mezclar consultas SQLAlchemy dentro del controlador, y devolvía `HTTPException` en lugar de las clases estándar `ResponseRest` y `ErrorRest`. Antes de integrarlo lo refactoricé separando `UsuarioRepository`, `AuthService` y `auth_controller`, incorporé un manejador global de excepciones para responder siempre con `ResponseRest`, añadí persistencia del contador `intentos_fallidos` con bloqueo al tercer intento, integré `AuditoriaService` para registrar intentos y bloqueos (`RF-01.04`), y agregué `SessionActivityService` para controlar la inactividad de 15 minutos y el cierre de sesión (`RNF-02`).
