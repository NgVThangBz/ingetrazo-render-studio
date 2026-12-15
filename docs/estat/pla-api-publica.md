# Pla: API pública de Render Studio i inventari de la sincronització amb el nucli (només estudi; res implementat)

Data: 15-12-2026. Codi mirat (només lectura): Render Studio 0.31.1 (`render_studio/`, amb `host_api.py` sense seguiment del fil del mode d'amfitrió), nucli `ingetrazo-src` (`core/scene_extras.py`, `core/extensions.py`, `views/extension_api.py`, `core/render_blender.py`, `core/style.py`), Visita virtual 0.1.0 (`blender/jobs.py`, `panel.py`) i `skp-dc-import` (`asset_manager/stand_in.py`, `skp_dc_import/enscape_*`). No he executat res. Qualsevol afirmació sobre «qui ho fa servir» ve d'un `grep` als repositoris locals (Plant Studio, LivePath i CTE **no** toquen Render Studio avui).

## 0. Resum en cinc línies
1. Avui **no hi ha cap API pública**: les altres extensions entren per accidents (`panel.write_studio_job`, `settings_store.clean`, el singleton `core.scene_extras`, claus de `plugin_data`/`group.ext["render_studio"]`). Només Visita virtual en depèn de debò, i ho fa amb *imports per nom* fràgils (`ingetrazo_plugin_render_studio` o `render_studio`).
2. El que ja és **contracte de fet** (format de dades) és bo i està documentat: `settings_store` (format 1), `group.ext["render_studio"]` (llums, `hide_in_render`), `plugin_data["render_studio"]`. El que és fràgil és el **codi cridable** (`panel.py` és de 3.468 línies i importa PySide; `write_studio_job` hi viu).
3. Proposta: **un paquet-façana `render_studio/api/`** (Python pur, sense Qt tret de la part de finestra), amb `API_VERSION`, `capabilities()`, funcions tipades i un `docs/API.md`. Les altres extensions el troben **pel nom del mòdul carregat** (`sys.modules`) amb una funció de descoberta ja escrita, i degraden si no hi és.
4. Al **nucli** hi ha d'anar el que no és propi de Render Studio: el *stand-in*, un registre d'extensions amb capacitats (`app.extension("render_studio")`) i la clau «ajustos de render del document». Render Studio no ha de ser «l'amo» de dades que llegeixen Visita, el render intern i la Library.
5. Primer pas petit i segur (sense tocar `panel.py`/`preview.py`): crear `render_studio/api/` amb **només lectura de dades** (`settings`, `capabilities`, `find`) + `docs/API.md` + proves, i fer que Visita la faci servir amb fallback. Esforç **S**.

---

## 1. Inventari: què ofereix Render Studio (i qui ho reutilitza)

Estabilitat: **P** = ja de facto públic (altres ho fan servir o és un format desat), **E** = estable però intern (cap consumidor extern, es pot publicar), **F** = intern/fràgil (no publicar tal com és).

| # | Element | On | Qui ho usa avui | Est. | Nota |
|---|---|---|---|---|---|
| 1 | Finestra de vista prèvia (`open_preview`, `ImageWindow`) i mode d'amfitrió (`HostSpec`, `HostSession`, `HostContext`, `HOST_API_VERSION=1`) | `panel.py::open_preview`, `preview.py`, `host_api.py` (nou) | Visita (`panel.py` ~783, crida `open_preview()` pelat i usarà `host=`) | **P** (el contracte `host_api` ja és versionat i en curs) | El fil `renderstudio-raigx` l'està implementant; la façana només l'ha de **re-exportar**. Obtenir el panell és `extension_panels()["extension_render_studio"].widget().studio_panel()` (fràgil: depèn del nom del dock). |
| 2 | Lectura/escriptura d'ajustos del **document** | `settings_store.py` (`clean`, `read`, `flat`, `style_parts`…), `studio_data.py::write`, clau `plugin_data["render_studio"]["settings"]` | Visita (`jobs._document_settings`, `studio_settings` importa `settings_store.clean`) | **P** (format 1 documentat al docstring; «public contract; version goes up») | Pur Python, sense Qt. És el millor candidat a publicar tal com és. |
| 3 | Ajustos **per escena** | `core.scene_extras.register("render_studio", _scene_capture, _scene_recall)` (`panel.py:2209`); dades a `view.extras["render_studio"]` | Visita (`jobs._raw_settings`, `points.RS_KEY`; fa servir `view.recapture`) | **P** (el format) / **F** (el registre és un singleton global, només queda registrat quan el panell és construït: Visita ha de cridar `_studio_panel()` perquè «its settings are kept in the scene only once its panel is built») | Risc 1 del §2. |
| 4 | `settings_digest` / «clau de memòria cau» dels ajustos | Visita `jobs.settings_digest` (és de Visita: `json.dumps(raw, sort_keys)`) | Visita | **E** | Hauria de ser de RS: `api.settings_digest(raw)` sobre els ajustos **nets** (si no, un camp nou de RS invalida/no invalida la memòria cau de Visita inconsistentment). |
| 5 | Presets de fàbrica i d'usuari, fitxers `.rsp` amb miniatura | `presets.py` (`studio`, `label`, `apply_sliders`), `preset_files.py` (`builtins`, `read`, `write`, `apply_to`, `look_of`, `Folder`), `user_presets.py`, `preset_gallery.py`, `preset_thumbs/` | ningú (només el panell) | **E** | Valen la pena: Visita/Plant Studio podrien oferir «aplica aquest look». Cal triar-ne una superfície petita: `list_looks()`, `look_settings(key)`, `apply_to(settings, preset)`. Les miniatures i la galeria (Qt) són **F**. |
| 6 | Export incremental + **escriptura de feina Blender** | `panel.py::write_studio_job` (línia ~299, funció de mòdul), `blender/studio_scene.py` (6.390 línies, s'executa **dins Blender**), `fast_export.py`, `live.py`, `blender_session.py`; `core.render_blender.write_job` | Visita (`jobs.py:153`: `importlib.import_module(rs.__name__+".panel").write_studio_job(...)` amb 25 kwargs, i després **reescriu el JSON** de la feina) | **P** però **F**: la signatura té ~28 arguments, és al fitxer de la interfície, Visita retoca el JSON a mà | Prioritat alta. Cal moure-la a `jobs.py` (sense Qt) i oferir `build_job(JobSpec) -> Job` amb un objecte tipat i `Job.patch_output(path, format, quality)` perquè ningú reescrigui el JSON. |
| 7 | Render de **panoràmiques** (`projection` 360/flat) | `output.py` (`clean`, `blender_settings`, `frame`), `style_panorama.py`, `studio_scene.py`; `write_studio_job` força Cycles si `projection in ("flat","360")` | Visita | **E** | Es publica dins del punt 6 (`JobSpec.projection`). |
| 8 | Contorns / estil de dibuix | `outlines.py` (`lineset`, `layer_image`, `strokes_svg`, `composite`, `LineSet`), `croquis_engine/`, `style_groups.py`, `depth_fx.py`, `settings_store.style` | LivePath/Plant Studio, no; el visor en viu del nucli té el seu estil | **E** | Candidat **mitjà**: `api.outlines.layer(viewport, camera, w, h, style)`. Depèn de `core.hlr`/`core.style`: risc de divergència amb el nucli (vegeu §2). |
| 9 | Materials i **substitucions temporals** (white_model, xray, ground material) | `materials.py` (`job_block`, `used_materials`, `material_kind`), `material_tools.py`, `opacity.py` (`SetMaterialOpacityCommand`), `presets.py` (`white_model`, `xray_opacity`), `studio_scene.py` | ningú | **F** | Els overrides viuen **dins la feina** (escena temporal de Blender), mai al document; no s'han d'exposar com a API sinó com a ajustos (`style.surface = "white"/"xray"`). |
| 10 | Llums (lliures i d'objecte), símbols fora del render | `lights.py` (`new_light`, `clean_lights`, `free_lights`, `group_lights`, `to_world`, `symbols_out_of_render`), `light_ops.py`, `light_view.py` | **skp_dc_import** (`enscape_lights.py`, escriu `ext["render_studio"]["lights"]` i `hide_in_render`), `asset_manager/stand_in.py` | **P** (format a `lights.py` docstring) | El format és el contracte; ara l'escriuen sense passar per RS. Publicar `api.lights.new_light/clean_lights/with_lights` perquè no copiïn l'esquema. |
| 11 | Widgets de UI reutilitzables | `widgets.py` (`Card`, `Section`, `Collapsible`, `SliderRow`, `ChoiceButtons`, `split_button`, `CentredButton`), `icons.py` (`icon`, `panel_icon`), `docs/estil/codi/{ui_kit,icons}.py`, `guia-estil-extensions/codi/` | La guia d'estil ja té **còpia pròpia** per extensió (`ui_kit.py`, `icons.py`) | **F** per a RS; **P** per a la còpia de la guia | No publicar els widgets de RS: la guia diu que cada extensió porta el seu `ui_kit`. Només cal assegurar que la còpia de la guia i la de RS no divergeixen. |
| 12 | Logger, ajuda | `ui_help.py` (`HelpDialog`, `show`), `help_text.py`, `locales/help.*.html` | ningú | **F** | No publicar. |
| 13 | Detecció / descàrrega de Blender | `blender_download.py` (`download_blender`, `installed_executable`, `supported`, `install_root`), `panel.py::check_blender/blender_or_none/set_blender_path`, `core.render_blender.find_blender` | Visita crida Blender a través del `Deps` (no cal API pròpia) | **E** | Candidat a **pujar al nucli** (l'issue #1919 ja ho planteja): una extensió de panos no hauria de dependre de RS per saber on és Blender. |
| 14 | Text / localització | `i18n.py` (`tr`, `catalog`, `localized_text`, `show_name_as`), `locales/*.json` (20 idiomes), `app.display_name` | cada extensió té el seu | **F** | No publicar. (`show_name_as` i «Render» és una convenció del nucli, `SHOWN_NAMES`.) |
| 15 | Proxies | `proxies.py` (`info_of`, `job_block`, `left_out`), `group.ext["proxy_tool"]` | `skp-dc-import` (només el format) | **E** | Només el format, ja compartit. |
| 16 | Càmera i marc | `view_camera.py` (`camera_dict`, `camera_key`, `frame_ratio`), `panel.render_camera()` | host API | **E** | Entra via `HostContext.camera()`. |

### 1.1 Què és ja de facto públic (cal congelar-ho i documentar-ho)
- Format de `plugin_data["render_studio"]` (v1), `view.extras["render_studio"]`, `group.ext["render_studio"]["lights"|"hide_in_render"|"stand_in"]`, `group.ext["proxy_tool"]`.
- Les funcions: `settings_store.clean(raw)`, `panel.write_studio_job(...)`, `panel.open_preview()`, `panel.render_camera()`, el nom del dock `extension_render_studio` i `StudioPanel.document_changed`.

### 1.2 Què és intern i fràgil (no s'ha de publicar)
`panel.py` sencer (3.468 línies, Qt), `preview.py` (`ImageWindow`), `widgets.py`/`icons.py`/`ui_help.py`/`help_text.py`, `expert.py`/`params.py` (registre d'ajustos: pot canviar), `blender/*` (s'executa dins Blender; el seu protocol és intern i el `fake_blender.py` el reflecteix), `material_editor.py`, `croquis_engine/`, `bindings.py`, `layouts.py`.

---

## 2. Inventari: què agafa Render Studio del nucli i com se sincronitza

| Què | Mecanisme actual | Punt de sincronització | Al nucli? | Duplicat a RS? | Risc de divergència |
|---|---|---|---|---|---|
| **Ajustos del document** | `app.set_document_data` / `scene.plugin_data["render_studio"]` (un `SetPluginDataCommand`; autodesat amb *debounce* a `panel._save_document_settings`) | `app.on_document_changed(...)` → `panel.document_changed()` | Sí (`core/history.py::SetPluginDataCommand`, `core/scene.py:247`) | `studio_data.write` fa un **subclass** privat de `SetPluginDataCommand` | Baix. Però l'autodesat al document és el que embruta «els ajustos globals» quan s'edita un punt (pregunta 2 del pla d'amfitrió). |
| **Ajustos per escena** | `core.scene_extras.register(...)` | `SavedView.extras["render_studio"]`; mostrar escena → `recall` → `apply_settings` | Sí (`core/scene_extras.py`) | No | **Alt**: el registre és global i es fa només quan el panell es construeix; un document obert abans de construir-lo no capturarà. Si RS no hi és, les claus es conserven (bé). |
| **Vistes desades / càmera** | `core/saved_views.py::SavedView` (`recapture`, `shown_state`) | `core.render_blender.SceneShown(scene, view)` mostra una escena mentre s'exporta | Sí | `view_camera.py` (`camera_dict`, `camera_key`) **duplica** `core.render_blender.camera_dict` (+ marc/`frame_shift`) | Mitjà: dues `camera_dict`; si el nucli afegeix camps (pla paral·lel, `frame_rect`) RS no els veu. |
| **Materials** | Registre del document (`scene.materials`) + `plugin_data["render_studio"]["materials"][<nom>]`; edicions via `RestampMaterialCommand`, `EditTexturedMaterialCommand` | `materials.used_materials`, `material_tools` | Registre sí; ajustos de render **només RS** | `opacity.py`/`material_tools.py` són ordres sobre el model (un pas d'undo) | Mitjà: les ordres de `core.history` són API **privada** (RS importa `_dirty_group_chunks`, un nom amb guió baix). |
| **Llums** | `scene.plugin_data["render_studio"]["lights"]` (lliures) i `group.ext["render_studio"]["lights"]` (d'objecte); a més `core.render_blender.clean_lights`/`aim_from_angles` | `lights.from_render_tab` converteix les llums del «Render tab» del nucli | El nucli té les seves llums al render intern | `lights.py` **duplica** `kelvin_to_rgb`, `aim_from_angles`, `angles_from_aim`, `clean_lights` del nucli | **Alt**: el render intern i el de RS poden interpretar diferent la mateixa llum. |
| **Capes / etiquetes** | `core.layers`, `SceneShown` aplica la visibilitat de la vista; `visibility.py` (`hidden_placements`, `hidden_left_out`) i `core.group.iter_placements` | A cada exportació | Sí | `hidden_left_out` és un patch propi per deixar fora l'amagat (`test_hidden_export_offline` ja falla perquè «el nucli ja deixa fora l'amagat») | **Mitjà–alt**: codi de RS que repeteix feina nova del nucli. Candidat a retirar. |
| **Style (estil de dibuix del nucli)** | `core.style.Style` (inclou `xray`, `xray_opacity`), `app.on_style_changed` | RS **té el seu propi** estil (`settings_store.style`: none/white/model/light/sketch/watercolour; `xray_opacity` 0.08) | Sí | **Sí**: dos «X-ray» (el del visor `core/style.py` amb `xray_opacity` 60 i el de RS «Raig X» per angle de visió, només a l'escena temporal de Blender) | **Alt per a l'usuari**: el mateix nom amb dos comportaments. Convé una nota a `API.md` i, a la llarga, que la UI de RS en parli com a «Raig X de render». |
| **Secció** | `core.section` (`cut_planes`, `fill_triangles`, `effective_fill`) + `section.py` (opcions de RS) | `core.render_blender.section_cuts` | Sí | `outlines.cut_planes`, `section.job_block` repeteixen part de la lògica | Mitjà. |
| **Stand-in / «no es renderitza»** | `group.ext["render_studio"]["hide_in_render"]` (llegit a `lights.symbols_out_of_render`); el crea `asset_manager/stand_in.py` i `skp_dc_import/enscape_assets.py` | exportació de RS | **No** (idea pendent a [[ingetrazo-core-standin-idea]]) | RS **és** qui interpreta la clau; el render intern del nucli no la coneix | **Alt**: una extensió (Library) escriu una clau del *namespace* de RS. Si RS no hi és, el stand-in surt al render del nucli. Això és **el motiu principal per pujar-ho al nucli**. |
| **Undo** | `core.history.Command`/`CompoundCommand`, `run(app, cmd)` | cada edició és un pas | Sí | No | Baix; però `Command` i `_dirty_group_chunks` s'importen per nom: cal una façana al nucli o acceptar-ne la fragilitat. |
| **Canvis de document** | `app.on_document_changed`, `on_style_changed`, `on_document_closed` | `ExtensionApp` (`views/extension_api.py` 153–180) | Sí | No | Baix. |
| **Visor en viu** | Vista prèvia pròpia (`live.py`, `LiveSession`, `blender/preview_server.py`), segueix la càmera del visor (`Navigator`) | `panel.render_camera()` | Visor 3D és del nucli; vista prèvia és de RS | Cap | Cap col·lisió (confirmat al pla d'amfitrió). |
| **Detecció de Blender** | `core.render_blender.find_blender` + `blender_download.py` | `QSettings` | Detecció sí; descàrrega **no** | `blender_download.py` és de RS | Mitjà: Visita i el render del nucli depenen d'una extensió per instal·lar Blender (issue #1919). |

### 2.1 El que caldria pujar al nucli perquè ni Render Studio ni la resta depenguin d'una extensió
1. **Stand-in** com a camp de `Group` (guardat a l'.igz, dibuixat translúcid pel visor, `ReplaceComponentCommand` el neteja, el render intern el salta). RS passaria a **llegir** el camp del nucli (compat: acceptar també `hide_in_render` antic). *És la peça amb més retorn.* Esforç **M** (PR a `ingelibre/ingetrazo`, l'usuari ja ha dit que es vol però no ara).
2. **Registre d'extensions amb capacitats**: `app.extension(name) -> object|None` (ara cal l'accident `extension_panels()["extension_render_studio"].widget().studio_panel`). Esforç **S** al nucli (`views/extension_api.py`/`core/extensions.py`). Fins que arribi, la descoberta per `sys.modules` (§3.3).
3. **Clau de document `render_settings`** neutra (el que avui és `plugin_data["render_studio"]["settings"]`) perquè el render intern i d'altres la llegeixin. Només si el nucli adopta el look de RS (ara «Render» ja és Render Studio inclòs); si no, deixar-ho.
4. **Descàrrega de Blender** (issue #1919): `core.render_blender.install_blender()` amb progrés. **S–M**.
5. **Retirar duplicats** a RS quan el nucli ja els fa: `visibility.hidden_left_out`, `kelvin_to_rgb`/`aim_from_angles` i `view_camera.camera_dict` (cridar els del nucli). Només després de provar-ho (sense això RS depèn d'una versió concreta del nucli).

### 2.2 Zones de divergència a vigilar (en ordre)
1. `scene_extras` registrat només quan el panell existeix. 2. Dues llums/càmeres/clean (`lights.py` vs `core.render_blender`). 3. Dos «X-ray». 4. Stand-in a una clau de RS. 5. Imports de noms privats del nucli (`_dirty_group_chunks`, `SetPluginDataCommand` heretat).

---

## 3. Proposta d'API pública

### 3.1 Forma: un paquet-façana `render_studio/api/` (no un fitxer sol)
```
render_studio/api/__init__.py     # re-exporta tot el públic; API_VERSION, capabilities(), find()
render_studio/api/settings.py     # get/put/clean/digest/diff dels ajustos (format 1)
render_studio/api/jobs.py         # JobSpec, build_job(spec) -> Job (sense Qt)
render_studio/api/looks.py        # list_looks(), look_settings(key), apply_preset()
render_studio/api/lights.py       # new_light, clean_lights, with_lights, mark_out_of_render
render_studio/api/host.py         # re-exporta host_api (HostSpec, HostAction, HostSession, HostContext, HOST_API_VERSION)
```
Regla: **res fora de `api/` és públic**. `api/` només importa Python pur de RS (sense `panel.py`); la part de Qt/finestra es carrega **mandrosament** dins `api.host.open_preview()`. Això permet fer `import ...api` en un entorn sense GPU ni panell (proves de Visita).

```python
API_VERSION = (1, 0)          # (major, minor); semver: major trenca, minor afegeix
def capabilities() -> dict:   # {"api": (1,0), "host_api": 1, "settings_format": 1, "panorama": True,
                              #  "presets": True, "lights_format": 1, "blender": "found"|"missing"|"unknown",
                              #  "version": "0.31.1"}
def find() -> ModuleType | None   # la façana de RS carregada, o None
```
Funcions principals (totes **sense Qt**, tret de les de finestra):
| Funció | Retorna | Substitueix |
|---|---|---|
| `settings.document(scene) -> Settings\|None` | ajustos nets del document | `jobs._document_settings` + `settings_store.read` |
| `settings.of_scene(view, scene=None) -> Settings\|None` | els de l'escena, o els del document | `jobs._raw_settings`/`studio_settings` de Visita |
| `settings.digest(settings) -> str` | text estable de caché | `jobs.settings_digest` de Visita |
| `settings.clean(raw) -> Settings` | normalitza (versionat, tolerant) | `settings_store.clean` |
| `looks.list() -> list[Look]` / `looks.apply(settings, key)` | presets de fàbrica i d'usuari | `presets`, `preset_files`, `user_presets` |
| `jobs.build_job(JobSpec) -> Job` | `Job(job_path, script_path)` + `Job.set_output(path, fmt, quality)` | `panel.write_studio_job` + el retoc de JSON de Visita |
| `lights.new_light(...)`, `lights.with_lights(ext, lights)`, `lights.mark_out_of_render(ext, on)` | dicts d'`ext` | còpies d'esquema a `skp_dc_import` |
| `host.open_preview(app, spec) -> HostSession\|None` | encapsula `studio_panel()`, versions i degradació | el codi de Visita `_studio_panel()` |

`Settings` i `JobSpec` són *dataclasses* petites (`to_dict`/`from_dict`, camps desconeguts ignorats) per tenir tipus i *autocompletat* sense enganxar els consumidors al diccionari cru.

### 3.2 Documentació i regles
- `docs/API.md` (català, repo públic: cap camí ni dades personals): contracte per funció, exemples de 5 línies, taula «versió → què afegeix», com provar sense GPU. Es genera a mà; el test `tests/test_api_surface.py` **comprova que els noms exportats a `api.__all__` coincideixen amb els documentats** (si algú n'afegeix un i no el documenta, falla).
- **Semver**: `API_VERSION` major/minor. Dins un major: només s'afegeix (funcions, camps opcionals, ids). Públic = tot el que és a `api.__all__` i el format de dades documentat. Resta = intern.
- **Deprecació**: un nom que es retira fa `DeprecationWarning` 2 versions menors de RS i apareix a `docs/API.md` amb data; el nom antic continua. Trencar només amb un major nou i avís al `CHANGELOG`/`PENDENT`.
- **Formats de dades**: `settings.version` ja existeix; afegir `settings_format` a `capabilities()`. Una versió de RS més nova que la que llegeix el consumidor: `clean()` ignora el que no coneix (ja ho fa).
- El contracte `host_api` es manté **separat** (`HOST_API_VERSION`) i la façana només el re-exporta, per no col·lidir amb el fil en curs.

### 3.3 Com la troba una altra extensió
IngeTrazo carrega les extensions **per ruta**, amb el nom `ingetrazo_plugin_<stem>` (`core/extensions.py:289`), i no hi ha cap registre públic (`app.plugins` no existeix; només `window.extension_panels()`). Per això:
1. **Ara** (sense tocar el nucli): una funció única `find()` que prova `sys.modules` en aquest ordre: `ingetrazo_plugin_render_studio`, `render_studio`; si no, `importlib.import_module("render_studio")` (com ja fa Visita), i després importa `<nom>.api` (relatiu al nom trobat: `importlib.import_module(mod.__name__ + ".api")`). *Mai* `import render_studio.api` amb nom pelat sol (és l'error que va fallar a Visita el 15-12). Cada consumidor la copia en 15 línies; si aquesta còpia es fa pesada, Render Studio publica `api/_discover.py` perquè sigui trivial de copiar.
2. **Quan el nucli ho tingui** (§2.1-2): `app.extension("render_studio")` retorna `api`/`None`, sense heuristiques.
3. Per a la finestra, `api.host.open_preview(app, spec)` fa internament `extension_panels()["extension_render_studio"].widget().studio_panel()` i comprova `host_api_version`.

### 3.4 Retrocompatibilitat (RS absent o antic)
- `find()` és `None`: el consumidor usa el seu camí «core» (Visita ja ho fa amb `how="core"`).
- RS present **sense** `api`: (0.31.1 i anteriors) el consumidor cau a l'accés antic documentat (`settings_store.clean`, `panel.write_studio_job`); `docs/API.md` en dóna la taula d'equivalències i la façana es declara «1.0 = 0.32.0».
- `capabilities()["api"] < (needed_major, needed_minor)`: el consumidor desactiva la funció i ho diu (mateix patró que `host_api_version`).
- Els alias antics (`panel.write_studio_job`, `settings_store.clean`) **es mantenen** com a embolcalls fins al major 2 (no es treuen botons ni funcions sense consultar).

### 3.5 Què val la pena ara i què no (per extensió)
| Peça | Visita virtual | LivePath | Plant Studio | Library/skp_dc_import | Decisió |
|---|---|---|---|---|---|
| `find()`+`capabilities()` | **Sí** | no | no | sí (per saber si RS hi és) | **Ara** |
| `settings.of_scene/document/digest/clean` | **Sí** (substitueix `jobs.py`) | no | no | no | **Ara** |
| `jobs.build_job` | **Sí** | no | no | no | **Ara** (però moure-ho fora de `panel.py` toca aquest fitxer: **després del fil d'amfitrió**) |
| `host` (re-export) | **Sí** | no | no | no | **Ara** (re-export trivial) |
| `looks.*` | opcional | no | pot («Aplica look») | no | Després |
| `lights.*` | no | no | no | **Sí** (esquema) | Després |
| `outlines.*` | no | possible (vistes de línia) | possible | no | No fins que hi hagi necessitat clara |
| widgets / icones | no | no | no | no | **No publicar** (guia d'estil: cada extensió el seu `ui_kit`) |
| Stand-in al nucli | no | no | no | **Sí** | Núcli, PR a part |
| Descàrrega de Blender | **Sí** | no | no | no | Núcli (#1919) |

Prioritat per a l'usuari: Visita virtual (únic consumidor real), després Library (stand-in/llums), després Plant Studio. LivePath no necessita res.

---

## 4. Fases, esforç, riscos, proves

| Fase | Contingut | Esforç | Toca fitxers del fil d'amfitrió? |
|---|---|---|---|
| **A** (recomanada primer) | `api/__init__.py`, `api/settings.py` (envolta `settings_store`), `capabilities()`, `find()`, `docs/API.md` (esbós), `tests/test_api_surface.py` + `test_api_settings_offline.py`. Sense tocar `panel.py`. | **S** (½–1 dia) | **No** |
| **B** | Visita passa a `api.settings`/`api.find` amb fallback (canvi a `visita_virtual/blender/jobs.py`) | **S** | No (altre repo) |
| **C** | `api/host.py` re-exportant `host_api` + `host.open_preview(app, spec)`; actualitzar `API.md` | **S** | Només lectura de `host_api.py` (esperar que el fil acabi) |
| **D** | Treure `write_studio_job` de `panel.py` a `render_studio/jobs.py` (Python pur), `panel.write_studio_job = jobs.write_studio_job` com a àlies; `api/jobs.py` amb `JobSpec`/`Job` | **M** (1–2 dies) | **Sí** (`panel.py`): **després** del fil d'amfitrió |
| **E** | `api/lights.py` i `api/looks.py`; Library fa servir `lights` | **S–M** | No |
| **F** | PRs al nucli: registre `app.extension`, stand-in, descàrrega de Blender | **M** cadascun (fora d'aquest repo) | No |

**Total RS (A–E): M–L (≈ 4–6 dies); nucli (F): L, a part i sense calendari.**

Riscos: (1) **congelar massa**: publicar el que encara canvia (`params.py`, `expert`) seria una càrrega; només s'exporta format de dades + 6 funcions. (2) **Doble camí** (nom `ingetrazo_plugin_*` vs `render_studio`) si es copia `find()` malament: prova de càrrega com a plugin (lliçó del 15-12 a la memòria de Visita). (3) Moure `write_studio_job` (fase D) pot trencar `reference_cases`/`tests/reference`: només un moviment amb àlies i les proves de referència abans i després. (4) `API.md` que s'envelleix: el test de superfície ho evita. (5) Que el nucli faci el mateix amb un altre nom (registre d'extensions): mantenir `find()` com a única cosa a canviar.

Proves (sense GPU, amb `bash tools/run_offline_tests.sh ../ingetrazo-src`): `api.__all__` = documentat; `capabilities()` sense panell construït; `settings.of_scene` amb escena sense ajustos → els del document → `None`; format futur (camp desconegut) no peta; `digest` estable i independent de l'ordre; **càrrega com a plugin** (paquet copiat a una carpeta d'extensions amb el nom `ingetrazo_plugin_render_studio` i `find()` el troba); `FakeRS` a Visita sense `api` (cau enrere). Per a fase D: les proves de referència existents `reference_cases` i `test_fast_export_offline`. A mà (no es pot automatitzar): finestra real amb punt real.

## 5. Recomanat: primer pas petit i segur
**Fase A**, només en fitxers **nous** (`render_studio/api/…`, `docs/API.md`, 2 proves): cap dependència de `panel.py`/`preview.py`/`host_api.py`, no col·lideix amb el fil d'amfitrió, no canvia el comportament. Valor immediat: Visita deixa de duplicar `_document_settings`, `_raw_settings`, `studio_settings` i `settings_digest` (≈ 40 línies) i la lectura d'ajustos queda versionada.

## 6. Preguntes obertes (usuari)
1. **Ubicació de la façana**: paquet `render_studio/api/` (recomanat, amb `API.md` i test de superfície) o simplement un `render_studio/api.py` amb `__all__`? I el nom públic cap a l'usuari/catàleg: «Render Studio» o el «Render» que mostra IngeTrazo (`SHOWN_NAMES`)?
2. **Stand-in i registre d'extensions al nucli**: vols que prepari el PR a `ingelibre/ingetrazo` (camp `Group.stand_in`, `app.extension(name)`) o primer queden només a l'API de RS i el nucli ho decideixes tu més endavant? (Ara el nucli ja inclou RS i el mantenidor ha dit que els canvis van a l'autor com a PR.)
3. **Congelar el que ja hi ha**: ¿mantenim `panel.write_studio_job` i `settings_store.clean` com a àlies compatibles fins a un «2.0» (recomanat), o prefereixes trencar-los quan Visita passi a l'API (només hi ha un consumidor)?

## No comprovat
Tot és lectura del codi. No he provat que `api/` es pugui importar sense PySide (`settings_store` ho diu: «Pure Python: no Qt»; `output`, `params`, `presets`, `section` que importa, no els he verificat un a un). No he llegit `host_api.py` sencer ni `preview.py` (en edició). No he revisat Plant Studio/LivePath/CTE més enllà d'un `grep` (cap referència a Render Studio). Els esforços són estimacions.

---

## 7. Estat d'implementació (15-12-2026, sobre 75e89a4; sense commit, versió no tocada)
**Fet (fase A + C):** `render_studio/api/` (`__init__.py`: `API_VERSION=(1,0)`, `capabilities()`, `find()`, `load()`; `settings.py`: `clean/document/scene_own/of_scene/digest/digest_of_scene/put_scene/put_document`; `host.py`: re-exportació de `host_api` + `panel_of/host_api_version/open_preview`), `docs/API.md`, `tests/test_api_offline.py` (superfície == documentat; import sense Qt ni `core` en un procés que els bloqueja; ajustos; descoberta; degradació del mode d'amfitrió). No s'ha tocat `__init__.py` del paquet ni cap fitxer existent.
**Decisions adoptades:** paquet `api/`, nom públic «Render Studio», àlies `panel.write_studio_job` i `settings_store.clean` es mantenen fins a la 2.0.
**No fet (fase D, `write_studio_job` fora de `panel.py`):** deixat. Obstacle concret: `write_studio_job` depèn de `_shared_copies`, `_model_kept`, `expanded_faces`, `document_lights` i `INSTANCED_FROM_FACES` (que són a `panel.py`), i quatre proves (`test_fast_export`, `test_hidden_export`, `test_instanced_export`, `test_doc_settings`) assignen `P.INSTANCED_FROM_FACES`/`P.write_studio_job` esperant efecte: si el codi viu a un altre mòdul, la constant canviada no s'aplica sense tocar les proves. Camí net: moure-ho tot junt a `jobs.py` (Qt-free), deixar a `panel.py` àlies i fer que les proves assignin a `jobs`. Esforç M; es fa millor amb la 1.1 de l'API (`api.jobs`).
**Esborrany PR al nucli:** [esborrany-pr-nucli-standin-i-extensions.md](esborrany-pr-nucli-standin-i-extensions.md) (no enviat).
**Pendent a Visita:** passar `jobs._document_settings/_raw_settings/studio_settings/settings_digest` a `api.settings` amb fallback (fase B, altre repo, no fet).
