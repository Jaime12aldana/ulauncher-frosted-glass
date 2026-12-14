# Guía breve — edición pública

1. Instala Ulauncher 6. Ábrelo una vez y sal desde la bandeja; Escape solo oculta
   la barra, no termina el proceso.
2. Desde este repositorio, instala el tema:

   ```bash
   bash install.sh --config-dir "$HOME/.config/ulauncher" --theme-only
   bash install.sh --config-dir "$HOME/.config/ulauncher" --theme-only --approve
   ```

3. Abre Ulauncher y elige `frosted-glass` en Preferencias.
4. Para restaurar, ciérralo y usa la ruta real que imprimió el instalador:

   ```bash
   bash rollback.sh --backup RUTA_REAL_DEL_RESPALDO --approve
   ```

## Ajustes manuales

- Usa la sesión Plasma Wayland para la personalización con compositor.
- Configura tu atajo de apertura desde las preferencias de Ulauncher.
- Elige fondo, colores y tema de Plasma en cada equipo; no se incluyen.
- El CSS aislado no habilita cápsula, blur ni acento dinámico: requieren los
  parches y el módulo nativo.

## Limitación actual

El módulo C no se publica mientras su procedencia/licencia no estén confirmadas.
No ejecutes la instalación completa en una máquina limpia esperando todas las
funciones: falta ese componente. Véase `native/README.md`.
Fuentes investigadas: `6.0.0.beta34.r2.g7801710`; otras versiones requieren adaptar
los parches.
