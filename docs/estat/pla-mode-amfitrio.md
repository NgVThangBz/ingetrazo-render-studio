# Pla: «mode d'amfitrió» de la finestra de vista prèvia de Render Studio (només estudi; res implementat)

Data: 15-12-2026. Codi mirat: Render Studio 0.31.1 (`render_studio/preview.py`, `panel.py`, `live.py`, `preview_nav.py`) i Visita virtual 0.1.0 (`visita_virtual/panel.py`, `points.py`, `blender/jobs.py`), només lectura.

## 0. Com és avui (fets del codi)
- **Una sola finestra per sessió**: `StudioPanel.preview()` crea `ImageWindow(Qt.Window)` un cop i la manté; `open_preview()` la porta davant i engega la vista en viu (`_start_live(prep=True)`). No és modal. Tancar-la crida `panel.preview_closed()` → `_stop_live()`.
- **Els botons d'acció viuen al constructor d'`ImageWindow`** (`preview.py` ~74–330), a `bar_preview`: botons de sincronització (`follow_camera`, `follow_changes`, `update`, accions compartides amb la barra d'eines), qualitat, `scene_btn` «Nova escena…», `snapshot_btn` «Desa la imatge…» (amb Copia), `render_btn` «Captura» (amb Render i desa…, Obre a Blender…). `set_mode("preview"/"rendering"/"final")` decideix què es veu; el mode «final» (retoc, «Desa la imatge…», «Torna a la vista prèvia») ja és un estat de la mateixa finestra.
- **Ajustos**: la finestra no en té; llegeix el panell (`StudioPanel.settings_dict()`, format 1). El panell els desa al document amb *debounce* (`_save_document_settings`, `plugin_data["render_studio"]["settings"]`) i, per escena, via `core.scene_extras.register("render_studio", _scene_capture, _scene_recall)`: capturar/actualitzar una escena desa `settings_dict()` a `view.extras["render_studio"]`; mostrar-la crida `_scene_recall` → `apply_settings(data)` (el panell, i per tant la finestra, canvia).
- **Càmera**: el viu segueix la del visor 3D (`Follow camera`) o una de pròpia (`live.frozen_camera`); `panel.render_camera()` tria la bona. `Navigator` (`preview_nav.py`) orbita/desplaça la del visor o la pròpia.
- **Visita virtual avui**: `panel._studio_panel()` (via `extension_panels()["extension_render_studio"].widget().studio_panel()`), `edit_light_here()` → `_show_scene(view)` (el visor ve a l'ull del punt) → `panel.open_preview()`; l'usuari després prem «Actualitza el punt» → `points.update_point(history, scene, view, app.viewport.camera)` = `view.recapture(...)` (càmera + capes + estil + extras de RS via `scene_extras`) + `force_360(view)`, tot en un `VisitCommand` (un pas d'undo). Per als panos llegeix `extras["render_studio"]` (`jobs.studio_settings`, `settings_digest`) i fa `panel.write_studio_job`.
- **Detall que importa**: `update_here` usa `app.viewport.camera`, però si l'usuari té «Segueix la càmera» apagat la vista prèvia mostra `frozen_camera`: avui el punt es desa amb una càmera diferent de la que es veia. El mode d'amfitrió ho ha d'arreglar (usar `render_camera()`).

## 1. API pública proposada (Render Studio la publica)
```python
panel = host.studio_panel()
panel.host_api_version          # int; 0/absent = no suporta. Actual proposta: 1
session = panel.open_preview(host=HostSpec(...))   # o dict; sense `host` = comportament d'avui
```
`HostSpec` (dict/dataclass, validat i «tolerant»: claus desconegudes s'ignoren):
| clau | significat |
|---|---|
| `id` | cadena de l'amfitrió («visita_virtual»), per a registre/estat |
| `title` | títol de la finestra («Visita virtual · Sala») |
| `actions` | llista `{id, label, icon, tooltip, primary, callback}`; `callback(ctx)` |
| `hide` | ids estàndard a amagar: `new_scene`, `save_picture`, `render`, `render_menu`, `final`, `expert`, `copy` (per defecte, en mode amfitrió: tot el que fa una captura o desa imatge) |
| `camera` | `"viewport"` (per defecte: segueix el visor) o una càmera/estat inicial; `ctx.camera()` sempre torna la que es veu (`render_camera()`) |
| `settings` | opcional: ajustos (format 1) a aplicar en obrir (p. ex. els del punt); sense això, els del panell |
| `on_close` | `callback(reason)`; reason ∈ `user`, `replaced`, `host`, `blender_lost` |
| `confirm_close` | `callable -> bool` o `None` (preguntar abans de tancar si hi ha canvis; veure §3) |

`open_preview(host=…)` retorna un **`HostSession`**: `.window`, `.close(reason="host")`, `.set_title()`, `.set_actions()`, `.snapshot()` (= `HostContext`), `.alive`. `HostContext` (el que rep el callback): `camera()` (còpia de `render_camera()`), `settings()` (`settings_dict()` net via `settings_store.clean`), `scene_data()` (el mateix que `_scene_capture`), `engine`, `size`, `dirty` (ha canviat des d'obrir), `session`. **Cap captura d'imatge**: tot surt d'objectes de Python que ja existeixen.

Canvis a Render Studio (esforç S–M):
1. `preview.py`: `ImageWindow.set_host(spec)`/`clear_host()`: crea botons propis a `bar_preview` (via `_in_bar`, guia d'estil: plans, amb icona, alçada `BAR_HEIGHT`), amaga els ids de `hide`, bloqueja `set_mode("final")` i `Render`, canvia el títol, desactiva `panel_btn`? (no: deixa «Panell»). Mai `setParent` (lliçó apresa): els botons es creen un cop i es fan `setVisible`.
2. `panel.py`: `open_preview(host=None)`, `host_api_version = 1`, `_host` (sessió actual), `preview_closed()` crida `on_close`. `render_camera()` ja existeix.
3. `HostSession`/`HostContext` en un fitxer nou `host_api.py` (Python pur, sense Qt tret de la finestra), amb docstring del contracte i `HOST_API_VERSION`.
4. Locales ca/es/en dels textos nous (pocs: títol per defecte, avís de canvis sense desar).

## 2. Què ha de desar el botó propi i relació amb «Actualitza el punt»
El botó propi **és** «Actualitza el punt»: `callback(ctx)` de Visita fa `points.update_point(history, scene, view, ctx.camera())` (ja recull càmera/ull i direcció, capes, estil i els ajustos de RS perquè `view.recapture` crida `scene_extras` → `_scene_capture`), `force_360`, un sol `VisitCommand` (un pas d'undo) i després tanca la sessió (`ctx.session.close("host")`) o la deixa oberta segons una opció. Si es vol evitar la dependència del singleton `scene_extras`, `ctx.scene_data()` dona el mateix dict i `points` pot escriure'l a `extras["render_studio"]` directament (decisió d'implementació). Elements que ja es desen: ull+direcció (càmera), capes, secció, estil de dibuix, ajustos de RS del punt. Cap imatge es genera: el pano es fa després amb «Genera».
- Ajust a Visita: `update_here` passa a utilitzar la càmera de `ctx` (no `app.viewport.camera`) quan hi ha finestra oberta.

## 3. Tancament, undo, canvis sense desar, canvi de punt
- **No modal i única**: es manté. Si l'usuari ja té la finestra oberta en mode normal, `open_preview(host=…)` la **reutilitza** (canvia a mode amfitrió, `on_close("replaced")` no s'envia: no hi havia amfitrió). Si ja n'hi ha un altre amfitrió, el primer rep `on_close("replaced")`.
- **Tancar amb la X**: `on_close("user")`; sense desar res (com ara). Opcionalment `confirm_close` per preguntar si hi ha canvis. El mode normal es restaura (botons, títol) tant si es tanca com si el callback tanca.
- **Canvis sense desar**: RS no té el concepte; els canvis es fan sobre el panell i **s'autodesen al document** (`_save_document_settings`) com ara. Per no embrutar els ajustos globals amb els d'un punt cal decidir (pregunta 2): (a) deixar-ho així; (b) a l'obrir, guardar `settings_dict()` + càmera, i en tancar sense desar **restaurar-los** (`apply_settings`). (b) és ~S i dona «Cancel·la» real.
- **Undo**: el nucli/Visita; el callback fa un únic pas (`run(history, mutate)`). La finestra no toca l'undo. Ctrl+Z amb la finestra oberta continua valent per al document; no per als ajustos (de RS) del panell (limitació coneguda).
- **Canviar de punt amb la finestra oberta**: mostrar una escena crida `_scene_recall` i canvia el panell sota els peus de l'usuari. Política recomanada: Visita avisa (`ctx.dirty` → «Desa els canvis del punt abans?» Sí = callback; No = descarta i restaura) i actualitza el títol (`session.set_title`); la sessió continua oberta i passa al punt nou. Sense avís, el canvi es perdria en silenci.
- **Nucli**: el nucli no té vista prèvia pròpia amb la qual col·lisioni aquesta finestra (només el visor 3D). L'orbitació amb «Segueix la càmera» mou el visor: és el comportament actual i és el que Visita vol (l'ull es llegeix del visor). Si l'usuari orbita, l'ull del punt es mou: Visita llegeix `eye()` i `forward()`; documentar-ho.

## 4. Contracte versionat, proves, riscos, fases
- **Propietari**: Render Studio publica `HOST_API_VERSION` (enter, compatible cap enrere dins un mateix major) i `host_api_version` al panell; Visita consumeix. Detecció: `getattr(panel, "host_api_version", 0) >= 1 and hasattr(panel, "open_preview")`. Si no: **cau al flux actual** (`open_preview()` sense host + «Actualitza el punt» al panell de Visita, que s'ha de conservar visible). Si més endavant Visita s'integra a RS, el contracte ja és intern (mateix procés), i el `HostSpec` desapareix o es converteix en una crida directa.
- **Proves sense GPU** (RS): `tests/test_host_offline.py` amb el `fake_blender.py` i el panell offscreen de `reference_cases` (ja es fa a `test_live_offline`): botons amagats/visibles, que no hi ha «Nova escena/Desa/Captura», el callback rep la càmera de `render_camera()` amb Follow off, `on_close` amb X/`replaced`/`host`, que el mode normal es restaura (botons idèntics), que `host=None` és idèntic a l'actual, que un `hide` desconegut s'ignora, `restore` en tancar (si s'adopta). (Visita): un `FakeRS` amb i sense `host_api_version` (cau enrere), el callback fa un sol pas d'undo i desa càmera/ajustos. Prova a mà (GPU): finestra real amb punt real.
- **Riscos**: (1) estat de la finestra única compartida i l'autodesat al document (pregunta 2); (2) `scene_extras` global: el callback depèn de què hi ha registrat; (3) dues extensions amb versions desfasades → capability + degradació; (4) UI estreta de la barra (afegir un botó amb text llarg: `QSizePolicy.Ignored`, guia d'estil); (5) usuaris amb el mode final: es bloqueja; (6) no tocar `setParent`.
- **Fases i esforç (T-shirt)**: F0 prova de concepte local de `set_host` amb un botó fix (S, ½ dia) · F1 `host_api.py` + `open_preview(host=…)` + proves offscreen + càmera correcta (M, 1 dia) · F2 Visita consumeix: callback, canvi de punt amb avís, fallback + proves (S–M, ½–1 dia) · F3 restauració/Cancel·la i locales/ajuda (S) · F4 revisió de GUIA i proves reals amb GPU (S). Total **M** (≈ 2,5–3 dies).

## Recomanació
**Fer-ho**, en dues peces: primer l'API a RS (F1) amb versió 1, després el consumidor a Visita amb fallback. El botó propi ha de fer «Actualitza el punt» i tancar. Reutilitzar l'única finestra (no una segona) i no tocar l'estat de la captura d'imatge. Corregir de passada que el punt es desi amb `render_camera()`.

## Preguntes obertes (usuari)
1. El botó propi tanca la finestra en desar o la deixa oberta per seguir ajustant el mateix punt?
2. Els canvis fets a la finestra, tancant sense desar, s'han de **desfer** (tornar els ajustos de RS i la càmera d'abans d'obrir) o es mantenen al panell/document com ara?
3. Canviant de punt amb la finestra oberta: avís «Desar els canvis?» (recomanat) o desar/descartar sempre en silenci?

## No comprovat
Cap execució: tot és lectura del codi. L'estimació d'esforç i que `scene_extras` capturi exactament el que Visita espera amb la finestra en mode amfitrió s'han de verificar en F1. El raig X queda com és (no tocat).
