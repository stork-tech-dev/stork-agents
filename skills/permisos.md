---
rutas: (?i)(api|routes|routers|views|controllers|endpoints)/|permiso|auth
contenido: (?i)@(router|app)\.(get|post|put|patch|delete)|requiere_|permiso|authorize
---
Revisá quién puede usar lo que cambió.
- Cada endpoint nuevo o modificado exige sesión y el permiso que corresponde. Compará con los endpoints vecinos.
- El control va en el servidor: ocultar un botón no alcanza.
- Un usuario no puede leer ni cambiar datos de otro cambiando un id.
- Nadie puede otorgarse permisos que no tiene.
