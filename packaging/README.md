# Distribución pública

Se excluyen capturas, respaldos, preferencias personales, binarios e historial
de desarrollo. La implementación C original queda excluida por licencia/origen
pendiente. El archivo privado de instalación completa no se publica aquí.

`python3 scripts/package.py` genera un archivo de estas fuentes públicas y sus
sumas SHA-256. No contiene el módulo C ni es un instalador completo de cápsula y
blur. Su metadato `native_source_included` es `false`.

El manifiesto usa rutas relativas y hashes conocidos. No garantiza compatibilidad
con cualquier versión de Ulauncher 6.

Un futuro paquete AUR completo debe resolver primero el componente nativo,
compilarlo para el Python de destino y declarar correctamente provides/conflicts
como variante de Ulauncher. No debe sobrescribir archivos de otro paquete ni
preferencias de todos los usuarios.

Referencias oficiales:
- https://wiki.archlinux.org/title/AUR_submission_guidelines
- https://wiki.archlinux.org/title/PKGBUILD
