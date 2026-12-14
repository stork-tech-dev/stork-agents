---
contenido: (?i)password|contraseñ|token|secret|clave|email|\bdni\b|cuit|tarjeta|celular|\blog(ger)?\.(info|warning|error|debug|exception)|print\(|console\.log
---
Revisá a dónde van los datos sensibles.
- Claves, tokens y contraseñas no salen en respuestas, registros, auditoría ni mensajes de error.
- Las respuestas no traen más datos personales que los que la pantalla necesita.
- No quedan claves ni datos reales escritos en el código o en los tests.
