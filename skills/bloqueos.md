---
contenido: (?i)for update|for_update|for share|\block\b|bloque[oa]|mutex|transacci
---
Revisá la concurrencia del cambio.
- Lo que se modifica tiene que ser exactamente lo que se bloqueó. Cuando una consulta bloquea y otra vuelve a leer, los datos pueden cambiar en el medio y cada una ver filas distintas.
- Todos los caminos que bloquean las mismas filas tienen que hacerlo en el mismo orden. Buscá en el repo los otros caminos.
- Leer un valor, calcular y escribirlo sin bloqueo puede pisar el cambio de otro usuario.
- Nada lento (red, archivos) con un bloqueo tomado.
