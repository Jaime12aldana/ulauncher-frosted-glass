# AGENTS.md — Ulauncher Google Search Customization

## Environment

- Operating system: Arch Linux
- Desktop: KDE Plasma 6, Wayland
- Application: Ulauncher 6.0.0.beta34.r2.g7801710
- Python: 3.14
- UI framework: GTK 3
- Custom theme: `frosted-glass.css`
- Window manager/compositor: KWin

## Objective

Customize Ulauncher to visually resemble the Google Search interface while preserving all existing functionality.

### Compact state

When the search field is empty:

- Display only the search bar.
- Use a pill-shaped container with perfectly semicircular ends.
- Hide all search results.
- Apply a subtle exterior shadow.
- Preserve the Frosted Glass appearance.
- Prevent rectangular blur artifacts outside the pill.

### Expanded state

When the user enters a query:

- Display matching results.
- Change the window border radius to approximately 28px.
- Preserve the shadow and translucent background.
- Keep the window properly positioned.
- Restore the compact state when the query becomes empty.

## Technical investigation

Inspect the following:

1. `ulauncher_window.py`
2. `results_view.py`
3. `theme.py`
4. `frosted-glass.css`
5. `settings.json`
6. The installed `native_blur` module and its Wayland/KWin integration.

Investigate the actual implementation of `native_blur.set_region()`.

Determine whether KWin's blur protocol supports rounded or nonrectangular regions. Do not assume GTK border-radius automatically clips compositor effects.

Investigate the relationship between the GTK window surface, shadow margins, CSS clipping, blur region and device scale factor.

## Implementation rules

- Preserve existing Ulauncher functionality.
- Do not remove the existing native blur integration without investigating it.
- Do not introduce unnecessary dependencies.
- Avoid changes to unrelated components.
- Prefer minimal, maintainable changes.
- Use four spaces for Python indentation.
- Avoid duplicated methods and conflicting CSS declarations.
- Keep compact and expanded state transitions synchronized with query updates.
- Preserve keyboard shortcuts, result navigation and extension functionality.

## Safety

- Work on local copies, not directly on system-installed files.
- Never use sudo automatically.
- Never overwrite system files without explicit approval.
- Create backups and a reversible installation procedure.
- Validate Python syntax before deployment.
- Do not assume successful compilation means successful GTK or Wayland behavior.
- Never disable sandbox protections to bypass permission problems.
- Do not modify unrelated KWin settings or system services.

## Testing

Verify:

1. Ulauncher starts without Python exceptions.
2. Empty query produces a compact pill.
3. Typing expands the interface.
4. Clearing the query restores compact mode.
5. Results and keyboard shortcuts continue working.
6. The shadow is visible and not clipped.
7. The blur region does not produce rectangular artifacts.
8. Window positioning remains stable.
9. No regression occurs when closing and reopening Ulauncher.

## Deliverables

- Modified source files in the workspace.
- An installation script requiring explicit user approval.
- A rollback script.
- A brief technical explanation of the changes.
- A verification report identifying tested and untested behavior.

If the requested blur shape cannot be implemented with the available KWin protocol, explain the limitation and propose the safest technically feasible alternative.