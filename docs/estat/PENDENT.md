# Estat i feina pendent (totes les extensions)

Actualitzat el 12-12-2026 (neteja de branques feta). Aquest és el document **mestre**; si tanqueu o obriu alguna cosa, poseu-ho aquí al dia.

## Les extensions

| Extensió | Carpeta | Repositori | Versió publicada |
|---|---|---|---|
| Render Studio | `render_studio/` | `moominot/ingetrazo-render-studio` | 0.31.0 (13-12-2026) |
| Render Studio Library | `asset_manager/` | `moominot/ingetrazo-skp-dc-import` | 0.8.0 |
| Components dinàmics | `dc_tools/` | el mateix | 0.3.9 |
| Fitxers .skp | `skp_dc_import/` | el mateix | 0.8.1 |

Als dos repositoris, `main` és la branca bona.

## Render Studio dins IngeTrazo

- Des d'IngeTrazo 0.6.5 (9-12-2026) Render Studio hi ve inclòs i és el render principal (issue #9). El repositori continua sent on es desenvolupa; cada versió nova la porta IngeTrazo.
- El PR #12 (còpia de la 0.6.6, versió 0.30.5.1: **Highlights**, balanç de blancs en kelvin a la vista simple, **Horizon** amb foto pròpia) és fusionat. Proves a `tests/test_highlights_offline.py`. Sense provar dins Blender (compositor amb cel transparent).
- `layouts.BASIC` ha passat a 3: qui tingués una vista simple desada torna a la nova per defecte.
- Pendent a l'issue #9: respondre si la Render Studio Library entra en els plans d'integració.
- Tancats: #8 (Match Photo, arreglat a la 0.30.1) i #11 (panell construït quan cal, a la 0.30.5).
- Branques: el 12-12-2026 s'han esborrat a GitHub totes les fusionades i les superades de Render Studio, de la Library/dc_tools i del catàleg (49 remotes) i les locals que en depenien. També la descartada `wip/bento-panel-2026-11-25`. Al repositori només queda `main`. Als clons locals, `preview-improvement-plan` encara és a la carpeta `rs-preview-plan` (només local).

## Publicat a la 0.31.0 (13-12-2026); el que segueix sense provar dins IngeTrazo

Publicat com a 0.31.0 (etiqueta `v0.31.0`). Encara falta provar-ho dins IngeTrazo amb un model real. Només al repositori de Render Studio: res al nucli. Inclou també el cel (estrelles darrere els núvols i al mar, núvols grisos), el fons sincronitzat amb l'estil (check «Mateix fons que l'estil»; l'enllaç «foto meva com a fons» de Horitzó s'ha tret) i les traduccions de les 18 llengües.

**Pestanya Sortida**
- Grup **Fitxer**: format, qualitat JPEG, «Cel transparent» (amb icona) i **Capes (PSD)**.
- Grup **Capes** (icona de capes): els renders addicionals que es guarden per retocar a la finestra de la imatge, cadascun el seu: **Distàncies**, **Materials** i **Llum**. Cada un afegeix un render ràpid; el fitxer és `<imatge>.depth.npz` (claus `depth`, `solid`, `ids`, `names`, `light`). Les claus del treball són `depth`, `keep_materials` i `keep_light` (no `materials`: és la taula de materials del dibuix, ja hi era).

**Finestra de la imatge final** (targetes, només les que el render ha guardat)
- **Distància**: boira, desenfocament, zona nítida, botó Focus (clic a la imatge) i cel nou. `depth_fx.py`.
- **Material**: «Tria», clic a la imatge i to, saturació, exposició i calidesa d'aquell material. `material_fx.py`. El vidre també es pot triar.
- **Llum**: llum directa (ombres), llum de rebot (només Cycles) i reflexos, de 0 a ×2. Les quotes es calculen al compositor (un render a mitja mida) i valen 1 = la imatge tal com va sortir. `light_fx.py`. EEVEE no separa el rebot: la seva llum directa és tota la difusa.
- Els sliders de distància i de material treballen sobre una còpia reduïda en imatges de més de 1000 px; en desar es fa a mida completa. Cycles no denoisa els renders d'una mostra (profunditat, ids).

**PSD amb capes** (Fitxer ▸ Capes (PSD)): un segon render a mida completa per a la llum (dobla el temps); `<imatge>.psd` de 16 bits escrit a mà, capes Emissió i cel (Normal) + Llum directa, Llum de rebot i Reflexos (Addició) que apilades donen la imatge exacta. En desar o copiar la imatge, el PSD es copia al costat. Provat amb GIMP 3.2 real. L'avaluació és als apunts del fil «Avaluar exportar passades a GIMP».

**Altres canvis**
- Botó **Focus al grup Càmera** del tauler: clic a la vista prèvia posa el punt focal a la distància del model clicat.
- **Profunditat de camp**: el control vol dir el mateix desenfocament a qualsevol distància (abans era quasi invisible). Els dibuixos amb un valor guardat es veuran més desenfocats. Per a focus a més de ~20 m arriba al límit de Blender (f/0.1) abans del final del slider.
- **Descarregar Blender amb un clic** (caixa «cal Blender» i grup «Blender» a Expert): Blender portàtil oficial amb comprovació SHA-256.
- **Material del terra** a la vista simple només amb el terra «Custom» (`layouts.BASIC` puja a 4).

**Sense provar**: tot dins IngeTrazo amb un model real; la vista prèvia en viu amb aquestes opcions (només el camí del treball complet); models grans; imatges de 4000 px de punta a punta; Krita i Photoshop amb el PSD; Highlights combinats amb el retoc; el soroll del rebot amb qualitat esborrany (el control l'amplifica); les traduccions són només català i castellà (les altres 16 llengües, en anglès).

**Idees pendents**
- (Fet, sense confirmar) El PSD ja surt del mateix render que el final: `capture_light` afegeix les quotes i un node File Output al compositor; si falla, torna al segon render.
- (Fet, sense confirmar) Capes de Sortida i PSD lligats: el grup «Capes» té Distàncies, Materials, Llum i Oclusió ambiental (només PSD) més «Desa un PSD amb aquestes capes»; el PSD només té les marcades (sense res marcat, la llum) i les caselles serveixen també amb formats de 16 bits (sense retoc a la finestra). Llum → cel, emissió, vidre, directa, rebot i reflexos; Distàncies → profunditat amagada; Materials → carpeta de màscares amagades. Mateix render que el final. Provat amb GIMP 3.2 i Blender 5.3. Pendent: Krita/Photoshop, 4000 px, el vidre amb EEVEE. El retoc de llum de la finestra reaprofita les quotes del PSD (mitja mida, del mateix render) i no fa el render de llum a part quan hi ha PSD amb Llum.
- Retoc de material amb versió ràpida també per al desenfocament a mida completa en desar (~8 s a 4000 px, 2 GB de memòria).
- Fer el segon «solid» només si hi ha vidre visible; a Cycles el render dels ids pot anar a meitat de resolució.
- Mirar `test_hidden_export_offline` i `test_expert_offline`: fallen també sense aquests canvis.

## Peticions obertes (comproveu-ne l'estat abans de fer res)

- Catàleg `ingelibre/ingetrazo-extensions`: la petició de Render Studio 0.30.0 (les de 0.29.0, Library 0.8.0 i dc_tools 0.3.9 es varen acceptar el 27-11-2026).
- IngeTrazo `ingelibre/ingetrazo`: **#1612** (Cut Opening: triar el pla enrasat amb la paret) i **#1590** (treure la marca a la secció que talla mostra el model sencer). Quan #1612 s'accepti, cal revisar `dc_tools`.
- `vicc3d/dispersa-ingetrazo` **#1** (extensió d'un altre autor): selecció ràpida en models grans.
- Ja acceptades: `ingelibre/ingetrazo` #1497 (traducció al català) i `iamahsanmehmood/openskp` #530.

## Feina que no és a `main` (branques de còpia)

Són còpies de feina de l'ordinador local, **sense revisar ni provar**. No les fusioneu senceres: trieu-ne el que calgui.

| Repositori | Branca | Què és |
|---|---|---|
| ingetrazo-skp-dc-import | `wip/local-dc-tools-0.3.6-uncommitted-2026-11-25` | **revisada: no hi queda res a recuperar** (el codi ja és a `main`; les proves que hi faltaven hi van entrar amb el PR #20) |
| ingetrazo-skp-dc-import | `wip/library-redesign-folder-2026-11-25` | **revisada: no hi queda res a recuperar** (esborrany anterior a la 0.8.0) |
| moominot/ingetrazo (*fork*) | `wip/wheel-guard-2026-11-25` | correcció del nucli perquè la roda no canviï valors (incidència #1483). Abans d'obrir cap PR, cal el vistiplau de l'usuari. Proves a mitges: les específiques passaven; no consta el resultat de la bateria sencera |
| moominot/openskp (*fork*) | `feat/instanced-definition-attribute-dictionaries` | atributs de definició a l'escena instanciada. L'usuari vol fer-ne una proposta més endavant (importar .skp sense aplanar) |

## Render Studio: després de la 0.30.0

- Provar-ho a fons dins el programa (tema fosc, finestres estretes: les mostres tenen amplada fixa; Materials, Llums i vista prèvia oberts alhora).
- Les mostres no s'han comparat amb el render final i encara tenen una llum pròpia per afinar. Decidir si es treu l'esbós de la llum.
- Desar configuracions amb nom a les finestres (ara només hi ha «Vista per defecte»).
- Les icones noves són només a Render Studio; `icons.py` hauria de ser igual a totes les extensions.
- La detecció de l'acabat del nucli llegeix «Marès» com a aigua (li falten lletres accentuades): correcció preparada per proposar a IngeTrazo, encara no enviada.
- Les captures del `README` de les finestres de Materials i Llums són les d'abans.
- Les traduccions als 18 idiomes que no són català ni castellà no les ha revisades cap parlant.

## Render Studio: pendent

Pla complet: [pla-render-studio.md](pla-render-studio.md). Pla de la vista prèvia en directe: [../preview-plan.md](../preview-plan.md) (P9 fet, la resta pendent de decidir).

- Aplicar el criteri de l'**ull i la vista bàsica** a Principal i Estil (a Entorn i Secció ja hi és).
- **Icones** davant el nom de cada grup: les targetes ja en tenen; comproveu que no en falti cap.
- **Fase 6**, blocs que falten: superfície d'un color i lux; gruix de la trama d'ombra, intensitat sobre color pla, aquarel·la, distància de la boirina i sol del panorama.
- El botó d'ajuda «?» de la capçalera es veu massa fluix.
- Potser reanomenar «Què renderitzar» a «Què es captura».
- El color i la trama de les **ombres** no es comporten com s'esperava: cal una imatge d'exemple abans de redissenyar-ho.
- El text llarg de l'ajuda només és en anglès, català i castellà.
- Algunes captures del `README` són antigues.
- Sense provar dins el programa: a la vista prèvia, desplaçar amb Maj i amb el botó central; a la 0.29.0 instal·lada des del `.zip`, les traduccions noves.

## Render Studio Library: pendent

- La captura del catàleg (`screenshots/asset_manager.webp`) encara mostra les cinc pestanyes antigues.
- `tests_su/test_asset_manager_library.py` falla «and the simple picture beside it» (també passava abans de la 0.8.0).
- Idea apuntada, no començada: que el *stand-in* sigui un concepte del nucli (vegeu `docs/estat/NOTES-TECNIQUES.md` del repositori de la Library).

## Components dinàmics i .skp: pendent

- `dc_tools` encara no té la protecció de la roda del ratolí.
- Els textos nous del pla de tall de `dc_tools` només són en català i castellà; traduïu-los quan #1612 s'accepti.
- De l'altre programa d'origen: importar el sol (pla acordat, no fet) i la resta de dades dels objectes de biblioteca (vegeu les notes tècniques).
- Proposta a openSKP (branca del *fork*, més amunt).

## Altres

- L'extensió temporal que instal·lava la traducció catalana ja no cal si la versió d'IngeTrazo instal·lada porta el català (#1497 acceptada).
- Congelacions amb models molt grans: vegeu les notes tècniques i `tools/gc_tune/` (repositori de la Library).
- Esborrany d'incidència no publicat sobre la triangulació de cares al nucli: només és a l'ordinador local.
