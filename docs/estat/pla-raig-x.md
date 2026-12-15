# Pla: preset «Raig X» a Render Studio (només estudi; res implementat)

Estat del codi mirat: `main` del repo render-studio (0.31.1). Data: 15-12-2026.

## 0. Troballa clau
Ja existeix el mecanisme exacte que cal, per a la «Maqueta blanca»: un **override de materials en temps de render dins l'escena de Blender**, que no toca el document.
- El document desa només ajustos (`scene.plugin_data["render_studio"]`, `settings_store.py`), mai materials modificats. Els materials desats són al registre del nucli (`scene.materials`) i viatgen al render com a glTF + `studio["materials"]` (specs).
- Cada render reconstrueix l'escena de Blender des del glTF; les mutacions (`white_model()`, `_one_material()`, `glass_see_through()`) viuen només a aquella escena.
- `look_model.py`/`params.py`: `surface.kind` = real/mono/paper/lux. Els presets de fàbrica (`preset_files.builtins()`) són combinacions d'aquests paràmetres. `style_parts()` → `apply_style()` (`blender/studio_scene.py` ~4481) tria l'override segons `surface`.
- Precedents per al mode d'alfa: `glass_see_through()` (~3693; Alpha + `DITHERED/HASHED` + `use_transparent_shadow`), `_clear_values` (~5410; posa i restaura alfa/transmissió d'un conjunt de materials) i `_apply_opacity_map` (~1479).
- El nucli ja té «raig X» al visor en viu: `core/style.py` (`xray`, `xray_opacity` 20–80 %). El render intern (`core/render_blender.py`) no té res d'això.

## 1. Interpretacions de «raig X»
| | A. Translúcid uniforme | B. Fresnel / «facing ratio» (recomanada) | C. Només envolvent |
|---|---|---|---|
| Què | Tots els materials alfa ≈ 0,15–0,3, color propi | Alfa = mix(alfa_vora, alfa_centre, facing): cares de cara gairebé invisibles, de perfil/vores opaques, tintat blau-gris suau | Parets/sostres translúcids; mobiliari, estructura i instal·lacions opacs |
| Resultat | Boirós; no se sap què és davant/darrere; sense vores | Aspecte «raig X/hologram»: es llegeix la geometria i els gruixos | Útil per a mostrar interior, però cal classificar elements |
| Cost | Mínim | Baix (3 nodes per material) | Mitjà: dependria de capes/IFC/noms (fràgil) |
| Risc | Poc útil visualment | Cal ajustar corbes | Heurística |

Recomanació: **B**, amb 2 controls (Opacitat de fons, Força de vora) i, opcional, contorns (la capa Contorns/`outline.on` ja existent dóna les vores nítides; el preset de fàbrica els activa, com «Maqueta blanca»). C es pot afegir després com a opció «Mantén opac: …» reutilitzant `keep_glass`-style.

## 2. On i com NO tocar els materials desats
- Nova opció `surface.kind = "xray"` (a `params.py`, choices, + camps `surface.xray_opacity`, `surface.xray_edge`). `look_model._style_from_v1/_mode/to_v1/not_in_v1` han de saber-ho: ara codifiquen el mode de format 1 + `style["parts"]` per a combinacions noves; «xray» entra pel camí `parts` (cap versió de format nova; `settings_store.style` ha d'acceptar `parts.surface == "xray"`). Un document antic obre igual; un nou en un Render Studio antic cau a «real» (verificar `clean`).
- A `style_parts()` + `apply_style()`: nova branca `surface == "xray"` → `xray_model(skip_ground=…, opacity, edge)`, germà de `white_model()`. Itera `_live_materials()` (exclou còpies «pristine»), per a cada Principled: guarda l'alfa existent (mult.), crea nodes Layer Weight (Facing) → Math/Map Range → Alpha; `surface_render_method="DITHERED"`/`blend_method="HASHED"`, `use_transparent_shadow=True`; transmissió 0 (en vidre, per no fer refracció cara). Salta `rs_section_cap`, terra (`IngeTrazo ground`, tractat per `_whiten_ground`-like) i cel/núvols (no són materials del model).
- Garanties: (1) només muta `bpy.data` de l'escena temporal; (2) no escriu a `plugin_data`; (3) desactivar el preset = `surface.kind="real"` → res executat; (4) `keep_pristine()` ja es desactiva quan hi ha estil ≠ real (`_patch_names` retorna None → es reconstrueix), així no hi ha estat brut entre renders.
- Interaccions: **vidre/aigua** ja són alfa (`_note_glass_alpha`/`glass_see_through`): en xray guanyen el valor més baix de (seu, xray). **Llums**: emissius no s'han de tocar (saltar materials amb Emission > 0). **Plantes/herba** (`build_grass`, cut-outs amb alfa d'imatge): multiplicar, no substituir. **Núvols/cel**: món, no afectats. **Retoc per profunditat** (`depth_fx`): fa servir el 2n depth que s'atura al vidre → en xray tot és «vidre»; cal desactivar-lo o documentar-ho (`_glass_in_view`/`_clear_sockets` ja detecten alfa<0,99, així que el depth es tractaria bé però serà lent). **Section/caps** (`rs_section_cap`): excloure.

## 3. Interaccions amb la resta
- **Exportació incremental/cache** (#1912): el glTF no canvia (l'override és a Blender) → la cache del model val. `_rest_signature(job)` inclou `studio.style` → el canvi de preset reconstrueix l'escena de Blender (esperat, com Maqueta blanca). Cap invalidació extra.
- **Preview/viu** (`live.py`, `preview.py`, `blender_session.py`): mateix job → el preset funciona. En EEVEE el DITHERED té soroll i flaix en moviment; previsualització acceptable.
- **Visita virtual**: `jobs.studio_settings` passa els ajustos nets pel `settings_store.clean` i `settings_digest` incorpora el JSON → un panorama amb xray s'invalida sol. Cal que `clean` conservi el camp; sense canvis al repo de la Visita.
- **Render intern del nucli** (`core/render_blender.py`) no llegeix l'estil de Render Studio; el preset no hi té efecte (només el render de Render Studio i panorames). Per al visor en viu, existeix `xray` del nucli (opcional: botó per sincronitzar-lo; fora d'abast).
- Contorns/PSD/SVG: el pipeline de Contorns «a través dels vidres» ja usa el 2n depth; amb xray es poden veure totes les arestes (potser massa) → l'usuari ho regula amb gruix.

## 4. Rendiment i qualitat
- **Cycles**: alfa translúcid = molts «pass-through» per raig; cal pujar `transparent_max_bounces` (≥ 16–32 a models amb molts plans) i fer servir shadow-transparency. Cost estimat 1,5–4× a escenes d'interior; soroll alt a baixes mostres (denoise ajuda; ja es fa servir). Un model gran (588k cares) pot ser 3–5× més lent.
- **EEVEE**: DITHERED/HASHED (ja usats) eviten l'ordre de cares; amb TAA es veu net, però soroll en moviment. BLENDED fallaria (ordre).
- Alternatives: *Workbench X-ray* (ràpid, sense GPU, sense llum, cap ombra; bo per a un mode «esquema», seria feina nova a l'script); *Wireframe + transparència* (modificador, més fràgil); *Holdout* no aplica. Mostra: la combinació «Raig X + Contorns» donarà un resultat tipus croquis tècnic amb poc cost.
- Limitacions: textures amb alfa (multiplicar); ombres (per defecte translúcides; opció «sense ombres» convé); vidres existents (veure dalt); objectes molt gruixuts es veuen molt més foscos a la vora (corba de fresnel).

## 5. Pros / contres / risc / esforç
**Pros:** encaixa amb l'arquitectura (un valor més d'`surface.kind`); no toca materials desats; cache i Visita funcionen; UI quasi gratuïta (paràmetres registrats a `params.py` donen mode expert/ull/restabliment). 
**Contres:** cost a Cycles; soroll en EEVEE viu; cal ajustar per veure bé (corba, tint); proves visuals només a mà; camps nous en document (compat endavant/enrere); locales (18 llengües a `locales/*.json`, mantingut a mà o via script).
**Riscos:** (1) `look_model` és subtil (combinacions «not in v1» i `parts`); (2) nodes de Blender 5.3 (noms de sockets: Layer Weight → «Facing»; usar fallbacks com `core["_set"]`); (3) depth_fx amb 2n depth; (4) tests de referència (`tests/reference`) no han de canviar.
**Esforç:** M (≈ 1–1,5 dies): F0 prototip (2–3 h) · F1 override + `parts` + tests (3–4 h) · F2 UI/preset de fàbrica + locales + ajuda (2–3 h) · F3 ajust de qualitat Cycles/EEVEE + proves (2–3 h).

## 6. Pla d'implementació
1. `params.py`: afegir «xray» a choices de `surface.kind`; `surface.xray_opacity` (0,02–0,6, def. 0,12), `surface.xray_edge` (0–1, def. 0,6), `when=` com `mono/lux`.
2. `look_model.py`: `_mode/to_v1/not_in_v1/_style_from_v1` + `parts`. `settings_store.py`: acceptar el valor al `style.parts.surface`. `panel.py::apply_style_block`: passar `opacity/edge` al bloc `style`.
3. `blender/studio_scene.py`: `style_parts()` + `apply_style()` + `xray_model()`; ajustar bounces/mostra de Cycles; excloure caps/emissius; tractar `keep_glass`.
4. `preset_files.py`: preset de fàbrica «X-ray» (xray + Contorns 0,8 + fons clar, `ground.on` segons gust).
5. Locales (`ca/es/en…`), `help_text.py`, miniatura a `preset_thumbs/`.
6. Proves: `tests/test_xray_offline.py` (to_v1/from_v1 round trip, `clean`, no muta settings), `tests/test_xray_blender.py` (fake/real bpy: després de `xray_model` els materials tenen Alpha enllaçat; el glTF d'entrada i `scene.materials` no han canviat; desactivar → idèntic). Seguir `tests/test_depth_blender.py`/`test_dof_blender.py`.
7. Prova sense GPU: **Blender 5.3 és a `C:\Program Files\Blender Foundation\Blender 5.3`**; una escena de 3 cubs + paret, 256×256, 16 mostres, `device=CPU`, EEVEE i Cycles, comparar amb/sense; també `tools/run_offline_tests.sh`. No tocar el programa en marxa: instància aïllada.

## 7. Prototip mínim (≈ 2–3 h, sense editar l'extensió)
Script Blender independent (`bpy`, a la carpeta d'esborranys) que carrega un glTF petit d'una casa de prova, aplica el node Facing-alfa a tots els Principled (opacitat 0,12, vora 0,6), renderitza Cycles CPU 64 mostres 800×600 + EEVEE, amb i sense Contorns, i guarda PNG per veure's. Decideix A/B/C, els valors i el cost real **abans** d'invertir en `look_model`.

## Recomanació
**Fer-ho**, com a variant B (Fresnel) d'`surface.kind="xray"`, amb override només a l'escena de Blender, després del prototip. Cap risc per als materials desats.

## Preguntes obertes (decideix l'usuari)
1. Quin estil: A (translúcid pla), B (fresnel, recomanat) o C (només envolvent)?
2. Ha de dependre de Cycles (qualitat) o ha de funcionar també a EEVEE/viu (ràpid, amb soroll)?
3. Vols ombres i emissius (llums) mantinguts, i els contorns activats per defecte al preset?

## No comprovat
Cap execució de Blender ni prova; res instal·lat ni modificat. Costos de rendiment són estimacions, no mesures; la compatibilitat de `settings_store.clean` amb `parts.surface="xray"` i els noms de sockets de Blender 5.3 s'han de verificar.
