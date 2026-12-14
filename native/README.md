# Desenfoque nativo: componente no incluido

La copia privada usa un módulo C `native_blur.c` suministrado localmente cuyo
origen/licencia no se han confirmado. No se publican ese archivo, los binarios
ni el archivo privado de instalación completa.

**Este repositorio aún no reconstruye la personalización completa por sí solo.**
El modo `--theme-only` sí permite instalar CSS e icono sin ese módulo.
`build.sh` informa de esta limitación y no descarga código.

Para añadir cápsula y blur a una instalación limpia hace falta confirmar la
procedencia/licencia del módulo o verificar una alternativa redistribuible.
