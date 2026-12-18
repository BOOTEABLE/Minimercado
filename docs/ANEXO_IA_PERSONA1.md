# Anexo: Declaración de Uso de Inteligencia Artificial (Persona 1 — Emily Ortega)

Este bloque cumple con el requisito del informe PDF de la **Tarea T02.03** (máximo 100 palabras en la revisión crítica):

---

**Herramienta utilizada:** Google Antigravity (modelo Gemini).

**Prompt utilizado:**
> "Implementa el servicio de login en Spring Boot para el módulo de seguridad de un minimercado (RF-01.03, RNF-02) usando BCrypt, que bloquee la cuenta al 3er intento fallido y emita un JWT con expiración de 15 minutos."

**Respuesta obtenida:**
La IA generó un método `login` anotado con `@Transactional` que incrementaba `intentosFallidos`, guardaba el usuario con `usuarioRepository.save(usuario)` y lanzaba `UnauthorizedException` (subclase de `RuntimeException`), emitiendo un JWT con expiración de 15 minutos sin control de inactividad ni registro en auditoría.

**Revisión crítica (93 palabras):**
El código respetó la arquitectura por capas (`Controller -> Service -> Repository`), pero presentó tres fallos críticos que corregí antes de integrarlo: 1) al lanzar `RuntimeException` dentro de `@Transactional`, Spring revertía el guardado de `intentosFallidos`, impidiendo el bloqueo al tercer intento; lo corregí agregando `noRollbackFor = UnauthorizedException.class`; 2) omitía registrar los intentos fallidos y bloqueos en la bitácora de auditoría (`RF-01.04`), por lo que inyecté `AuditoriaService`; 3) añadí `SessionActivityService` para revocar tokens en logout y cerrar sesiones tras 15 minutos de inactividad (`RNF-02`).
