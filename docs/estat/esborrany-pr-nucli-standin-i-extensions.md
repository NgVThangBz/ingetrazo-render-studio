# Esborrany (NO enviat): PR al nucli IngeTrazo — stand-in com a concepte del nucli i registre d'extensions

Estat: només text. L'usuari no ha demanat el PR; no s'ha obert res a `ingelibre/ingetrazo`. Context: [pla-api-publica.md](pla-api-publica.md) §2.1.

## Títol proposat
Extension API: `app.extension(name)` and a core «stand-in» flag on groups

## Motivació
1. **Trobar una altra extensió.** Avui un connector només la pot trobar per accident: `window.extension_panels()["extension_<stem>"].widget()` o `sys.modules["ingetrazo_plugin_<stem>"]` (el nom amb què `core/extensions.py` carrega cada plugin). Visita virtual i la Library ho fan així; un canvi de nom del dock ho trenca en silenci.
2. **Stand-in.** Un grup «no es renderitza, només ocupa lloc al dibuix» (objectes de la biblioteca Enscape, proxies lleugers) es marca avui amb `group.ext["render_studio"]["hide_in_render"]` + pintura translúcida, escrits per la Library. El render intern del nucli no el coneix; `ReplaceComponentCommand` no el neteja.

## Canvis proposats (petits, aïllats)
### A. `app.extension(name) -> object | None` (`views/extension_api.py`, `core/extensions.py`)
- Una extensió pot publicar el seu objecte públic: `app.publish(obj)` (a `setup(app)`), i una altra el recull amb `app.extension("render_studio")`; `None` si no hi és o no ha publicat res.
- Compatibilitat: res no canvia per a qui no l'usa. Render Studio publicaria el mòdul `api` (versió 1.0, `docs/API.md` de `ingetrazo-render-studio`). Mentrestant els consumidors fan servir `api.find()` (sys.modules).
- Proves: dues extensions de prova; l'una publica, l'altra la troba; una extensió que falla al `setup` no deixa res publicat.

### B. `Group.stand_in` (camp del nucli, guardat a l'.igz)
- Camp opcional (`None` o `{"paint": <pintura anterior>}`), serialitzat amb el grup; el visor el dibuixa translúcid de forma nativa (arregla les cares amb pintura pròpia que no es feien translúcides).
- `ReplaceComponentCommand.do()` el neteja i restaura la pintura (mínim: ~5 línies).
- El render intern (`core/render_blender.py`) el salta.
- Migració: en obrir, un grup amb `ext["render_studio"]["hide_in_render"]` i `["stand_in"]` es llegeix com a stand-in; Render Studio continua entenent la clau antiga.
- Proves: ida i volta .igz; substituir un component stand-in; el render no el conté; obrir un fitxer amb la clau antiga.

## Fora d'abast
Clau neutra de configuració de render a `plugin_data`, descàrrega de Blender (issue #1919): PR a part.

## Preguntes per al mantenidor
Preferència per `publish`/`extension` vs. un registre de capacitats (`app.capabilities(name)`)? Nom del camp (`stand_in`, `proxy`, `placeholder`)? Es vol que el render intern el salti per defecte?
