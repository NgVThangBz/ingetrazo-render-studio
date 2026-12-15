# API pública de Render Studio (versió 1.0)

Per a altres extensions d'IngeTrazo (Visita virtual, Render Studio Library, Plant Studio…). Tot el que es descriu aquí és **públic i estable** dins d'un mateix major; res més ho és. El pla i el raonament són a [`docs/estat/pla-api-publica.md`](estat/pla-api-publica.md); el contracte de la finestra en mode amfitrió, a [`docs/host-api.md`](host-api.md).

- Paquet: `render_studio/api/`. Python pur: s'importa **sense Qt i sense IngeTrazo** (només obrir la finestra necessita Qt).
- Versió: `api.API_VERSION == (1, 0)` (major, menor). `api.capabilities()` diu què hi ha.

## Trobar-la

IngeTrazo carrega cada extensió per ruta amb el nom `ingetrazo_plugin_<carpeta>`; **no s'ha de fer `import render_studio.api` amb el nom pelat** (falla dins el programa). Cal fer servir:

```python
import importlib, sys

def render_studio_api():
    """L'API de Render Studio, o None (no hi és o és anterior a la 0.34)."""
    for name in ("ingetrazo_plugin_render_studio", "render_studio"):
        pkg = sys.modules.get(name)
        if pkg is not None:
            break
    else:
        try:
            pkg = importlib.import_module("render_studio")
        except Exception:
            return None
    try:
        return importlib.import_module(pkg.__name__ + ".api")
    except Exception:
        return None            # Render Studio sense API: veure «Compatibilitat»
```

Si ja tens Render Studio a mà, `api.find()` i `api.load()` fan el mateix.

## Superfície

| Nom | Què fa |
|---|---|
| `api.API_VERSION` | `(major, menor)` de l'API. |
| `api.PACKAGE_NAMES` | Noms amb què es pot haver carregat el paquet. |
| `api.capabilities()` | `dict`: `api`, `host_api`, `settings_format`, `version` (de l'extensió), `panorama`, `scene_settings`, `document_settings`. |
| `api.find()` | El paquet Render Studio carregat, o `None`. |
| `api.load()` | El paquet `api` del Render Studio trobat, o `None` (no hi és o és molt antic). |
| `api.settings.KEY` | `"render_studio"`: la clau a `plugin_data`, a `view.extras` i a `group.ext`. |
| `api.settings.FORMAT` | Versió del format dels ajustos que escriu (`settings["version"]`). |
| `api.settings.clean(raw)` | Còpia **neta** d'uns ajustos (valors fora de rang retallats, claus noves ignorades); `None` si no n'hi ha cap d'útil. |
| `api.settings.document(scene)` | Ajustos nets que guarda el dibuix (`plugin_data["render_studio"]["settings"]`), o `None`. |
| `api.settings.scene_own(view)` | Ajustos propis d'una escena (`view.extras["render_studio"]`), nets; `None` si no en té. |
| `api.settings.of_scene(view, scene=None)` | Els de l'escena; si no en té, els del dibuix (si es passa `scene`). Això és el que veu el panell. |
| `api.settings.digest(settings)` | Text estable (clau de memòria cau): el mateix per als mateixos ajustos, sigui quin sigui l'ordre de les claus. |
| `api.settings.digest_of_scene(view, scene=None)` | `digest(of_scene(...))`. |
| `api.settings.put_scene(view, settings)` | Desa els ajustos (nets) a l'escena. No fa pas d'undo: fes-ho dins la teva ordre. |
| `api.settings.put_document(app, settings)` | Desa els ajustos nets al dibuix, **un pas d'undo**, sense comptar com a canvi del model; conserva materials i llums. Necessita IngeTrazo. |
| `api.host.HOST_API_VERSION` | Versió del mode d'amfitrió de la finestra (vegeu `host-api.md`). |
| `api.host.REASONS` | Raons de tancament que rep `on_close`. |
| `api.host.STANDARD_IDS` | Botons estàndard que un amfitrió pot amagar. |
| `api.host.HostAction` | Botó propi de l'amfitrió. |
| `api.host.HostSpec` | Què demana l'amfitrió a la finestra. |
| `api.host.HostContext` | Què rep el callback (càmera, ajustos, `dirty`…). |
| `api.host.HostSession` | La sessió oberta (`close`, `set_title`, `alive`…). |
| `api.host.ask_save_changes` | Diàleg «Desar els canvis?» per a `confirm_close`. |
| `api.host.DOCK` | Nom del dock de Render Studio (`extension_render_studio`). |
| `api.host.panel_of(app)` | El panell de Render Studio, o `None`. |
| `api.host.host_api_version(app)` | Versió del mode d'amfitrió instal·lada (0: cap). |
| `api.host.open_preview(app, spec)` | Obre la finestra en mode amfitrió. Torna la `HostSession`, o `None` (sense Render Studio, sense mode d'amfitrió o sense Blender). |

### Exemple de consumidor

```python
api = render_studio_api()                      # funció de dalt
if api is not None and api.API_VERSION >= (1, 0):
    cfg = api.settings.of_scene(view, app.scene)          # None: res a llegir
    key = api.settings.digest(cfg)                         # per a la memòria cau
    session = api.host.open_preview(app, {"id": "visita_virtual", "title": "Punt",
        "actions": [{"id": "save", "label": "Desa el punt", "callback": desa, "primary": True}]})
    if session is None:
        ...                                    # camí propi (panell de l'extensió)
else:
    ...                                        # camí sense Render Studio
```

## Compatibilitat i versions

- **Semver.** Dins un mateix major només s'**afegeix** (funcions, camps opcionals, ids). Es trenca només amb un major nou, anunciat a `CHANGELOG`/`PENDENT`. El menor puja quan s'afegeix alguna cosa; mira `capabilities()` en comptes de comparar versions de l'extensió.
- **Públic** = els noms de la taula d'amunt i els formats de dades documentats (`settings_store.py`: `plugin_data["render_studio"]`, `view.extras["render_studio"]`, `group.ext["render_studio"]["lights"|"hide_in_render"]`). **Tota la resta** (`panel.py`, `preview.py`, `widgets.py`, `params.py`, `blender/`…) és intern i pot canviar sense avís.
- **Deprecació.** Un nom públic que es retira avisa amb `DeprecationWarning` durant almenys dues versions menors i es manté fins al major següent. Els noms antics `panel.write_studio_job` i `settings_store.clean` **es mantenen fins a la 2.0** (només els fan servir extensions anteriors a l'API).
- **Dades.** Els consumidors han d'ignorar les claus que no coneixen; `settings.clean` ho fa per ells. Una versió de Render Studio més nova que la del consumidor no el trenca.
- **Render Studio absent.** `find()`/`load()` tornen `None`; `open_preview` torna `None`; `settings.*` funciona igualment sobre dades (no necessita el programa).
- **Render Studio anterior a l'API** (≤ 0.33): no té `api`; el consumidor cau a l'accés antic: `settings_store.clean`, `panel.write_studio_job`, `panel.open_preview(host=…)` (0.33 en mode amfitrió).
- **Versions.** 1.0: ajustos, descoberta, re-exportació del mode d'amfitrió. Previst: 1.1 `jobs` (escriptura de feines sense Qt), `looks`, `lights`.

## Proves

`tests/test_api_offline.py` comprova que els noms públics (`__all__`) són exactament els d'aquesta taula, que el paquet s'importa sense Qt (en un procés a part que bloqueja PySide) i el comportament dels ajustos.
