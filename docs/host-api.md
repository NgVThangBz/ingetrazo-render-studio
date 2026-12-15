# API d'amfitrió (versió 1)

Una altra extensió (l'«amfitrió», p. ex. Visita virtual) pot obrir la finestra de vista prèvia de Render Studio com a eina pròpia.

## Detecció

```python
panel = ...  # el StudioPanel de Render Studio
if getattr(panel, "host_api_version", 0) >= 1:
    session = panel.open_preview(host={...})
else:
    panel.open_preview()   # camí antic
```

`host_api_version` només puja en canvis incompatibles; les claus noves s'afegeixen i les desconegudes s'ignoren.

## `panel.open_preview(host=None) -> HostSession | None`

Sense `host`, la finestra és la de sempre. Amb `host` (un `HostSpec` o un dict) retorna una `HostSession`, o `None` si l'especificació no val (cal `id`), no hi ha Blender o hi ha un render en marxa.

### HostSpec
| clau | sentit |
|---|---|
| `id` | identificador de l'amfitrió (obligatori) |
| `title` | títol de la finestra |
| `actions` | llista de `HostAction`; la primera és la principal si cap ho és |
| `hide` | ids estàndard a amagar: `new_scene`, `save_picture`, `render`, `render_menu`, `expert`, `copy`, `final`. Per defecte, tots |
| `settings` | ajustaments a aplicar en obrir |
| `confirm_close(ctx)` | cridada en tancar amb canvis: retorna `"save"`, `"discard"` o `"cancel"` |
| `on_close(reason)` | `saved`, `discarded`, `host`, `replaced` (`blender_lost` reservat) |

### HostAction
`id, label, callback(ctx), icon="save", tooltip="", primary=False, closes=True`. El `callback` rep un `HostContext`; si retorna `False` o llança una excepció la finestra queda oberta; si no, i `closes`, es tanca **sense** desfer els canvis.

### HostContext
`camera()` (còpia de la càmera que es VEU, mai la del visor 3D si «Segueix la càmera» està apagat), `camera_changed`, `settings()` (nets, via `settings_store.clean`), `scene_data()`, `dirty`, `navigation`, `window`, `session`, `host_id`.

### HostSession
`alive`, `window`, `dirty`, `context()`, `save()`, `reset_view()`, `set_title(text)`, `set_actions(actions)`, `close(reason="host", restore=False)`, `ask_close()`.

## Comportament
- En obrir es guarda una instantània d'ajustaments i càmera. Tancar sense desar (X, Esc, `close(restore=True)`) la restaura.
- La **navegació** comença sempre bloquejada (cadenat a la barra); no es recorda. Bloquejada ignora ratolí, roda i teclat sobre la vista, però no els controls d'estil, llums o materials. «Restableix la vista» torna a la càmera del punt.
- Mentre l'amfitrió té la finestra, el desat automàtic del document queda suspès i el render/Blender del panell, bloquejats.
- Una segona obertura amb `host` substitueix la primera (`on_close("replaced")`, amb restauració).
- `host_api.ask_save_changes(parent, name)` és una pregunta reutilitzable «Desar els canvis?».

## Canvis necessaris a l'amfitrió
Fer servir `ctx.camera()` i `ctx.settings()` (no `app.viewport.camera`), tornar `False` si desar falla, oferir `confirm_close` i mantenir el camí antic si la versió és absent.
