# Ulauncher Frosted Glass

Personalización de Ulauncher 6 para Arch Linux y KDE Plasma Wayland: fondo
translúcido, resultados redondeados y coincidencias en negrita con contorno gris.

## Alcance de esta edición pública

Se pueden instalar **el tema CSS y el engranaje blanco**. También se conservan
los parches Python y el seguimiento del acento de Plasma para mantenimiento.

**El módulo C de desenfoque no se incluye todavía**, porque falta confirmar su
origen/licencia. Este repositorio aún no reconstruye la personalización completa
en una máquina limpia. El tema aislado no añade cápsula, blur ni acento dinámico
a Ulauncher estándar. Consulta [native/README.md](native/README.md).

## Instalar el tema

Con Ulauncher 6 instalado, ábrelo una vez y sal completamente desde la bandeja.
Desde la carpeta clonada:

```bash
bash install.sh --config-dir "$HOME/.config/ulauncher" --theme-only
bash install.sh --config-dir "$HOME/.config/ulauncher" --theme-only --approve
```

La primera orden previsualiza. La segunda respalda e instala CSS y SVG sin sudo.
Vuelve a abrir Ulauncher y selecciona **frosted-glass** en Preferencias.

El celeste de respaldo es `#87cefa`; el contorno de coincidencias es `#606060` y
el fondo tiene un tinte oscuro al 46 %. El acento secundario dinámico requiere
además los componentes Python de esta personalización.

## Restaurar y verificar

Con Ulauncher cerrado, usa la ruta impresa por el instalador:

```bash
bash rollback.sh --backup RUTA_REAL_DEL_RESPALDO --approve
```

```bash
python3 -m unittest discover -s ./tests -v
```

Compatibilidad de fuentes investigada: `6.0.0.beta34.r2.g7801710`. La instalación
completa rechaza fuentes desconocidas; otras versiones requieren revisión.
No se cambia KWin ni se ejecuta sudo automáticamente.

- [Guía breve](GUIA_INSTALACION.md)
- [Distribución y compatibilidad](packaging/README.md)
- [Verificación](VERIFICATION.md)
- [Colores guardados](config/color-presets.json)

## Origen y licencias

Los componentes derivados de Ulauncher conservan GPL-3.0-or-later y sus avisos.
Consulta [NOTICE.txt](NOTICE.txt) y [LICENSES](LICENSES). No se declara una
licencia global nueva para el resto de archivos.
