# Estat i feina pendent (totes les extensions)

Actualitzat el 21-12-2026 (Render Studio 0.37.0 publicada el 20-12-2026; algunes seccions de més avall són d'abans i cal comprovar-les al codi). Aquest és el document **mestre**; si tanqueu o obriu alguna cosa, poseu-ho aquí al dia.

## Les extensions

| Extensió | Carpeta | Repositori | Versió publicada |
|---|---|---|---|
| Render Studio | `render_studio/` | `moominot/ingetrazo-render-studio` | 0.37.0 (20-12-2026) |
| Render Studio 360 Tour | `visita_virtual/` | `moominot/ingetrazo-render-studio-tour` | 0.5.0 |
| Render Studio Library | `asset_manager/` | `moominot/ingetrazo-skp-dc-import` | 0.9.0 (20-12-2026) |
| Components dinàmics | `dc_tools/` | el mateix | 0.3.9 |
| Fitxers .skp | `skp_dc_import/` | el mateix | 0.8.1 |

Als dos repositoris, `main` és la branca bona.

## Enllaç amb la Biblioteca (a `main`, sense publicar)

El botó **Biblioteca** al costat de Materials i Llums, i desar-hi llums i materials (`library_link.py`). La pestanya Llums de la Biblioteca 0.9.0 el necessita: funcionarà quan es publiqui una versió de Render Studio posterior a la 0.37.0.

## Llums com a objectes i forma IES (en una PR, sense publicar)

Cada llum nova és un component del dibuix (`light_object.py`) i la forma IES es pot definir a Expert (`profile`, només Cycles). Pendent:

- Provar-ho a mà a Windows i amb un model gran: moure una llum amb l'eina d'IngeTrazo torna a exportar el model a la vista prèvia (no s'ha mesurat).
- Una llum d'àrea posada **sobre un altre objecte** no gira el seu rectangle quan l'objecte gira al voltant de l'eix de la llum (ja era així; s'ha deixat perquè els dibuixos desats no canviïn).
- «Mostra a la vista 3D» amaga els feixos, no les figures (s'amaguen com qualsevol objecte).
- Els textos nous només són en català i castellà.

## Render Studio dins IngeTrazo

- Des d'IngeTrazo 0.6.5 (9-12-2026) Render Studio hi ve inclòs i és el render principal (issue #9). El repositori continua sent on es desenvolupa; cada versió nova la porta IngeTrazo.
- El PR #12 (còpia de la 0.6.6, versió 0.30.5.1: **Highlights**, balanç de blancs en kelvin a la vista simple, **Horizon** amb foto pròpia) és fusionat. Proves a `tests/test_highlights_offline.py`. Sense provar dins Blender (compositor amb cel transparent).
- `layouts.BASIC` ha passat a 3: qui tingués una vista simple desada torna a la nova per defecte.
- Pendent a l'issue #9: respondre si la Render Studio Library entra en els plans d'integració.
- Tancats: #8 (Match Photo, arreglat a la 0.30.1) i #11 (panell construït quan cal, a la 0.30.5).
- Branques: el 12-12-2026 s'han esborrat a GitHub totes les fusionades i les superades de Render Studio, de la Library/dc_tools i del catàleg (49 remotes) i les locals que en depenien. També la descartada `wip/bento-panel-2026-11-25`. Al repositori només queda `main`. Als clons locals, `preview-improvement-plan` encara és a la carpeta `rs-preview-plan` (només local).

## Render Studio 0.31.1 (publicada el 14-12-2026)

Etiqueta `v0.31.1`, release, catàleg propi al dia i petició al catàleg oficial (`ingelibre/ingetrazo-extensions`). Contorns a través dels vidres (Estil ▸ Contorn, també a Expert), capa «Contorns» al PSD i SVG (Sortida ▸ Capes ▸ Contorns), PSD des del mateix render, llum de la finestra reaprofitada (i arreglada amb vidre), extensió de línies mesurada on hi ha les línies, «Traç irregular» a tot arreu, textos nous als 20 idiomes. Pendent: la capa de contorns no hi és als formats profunds (16 bits, EXR), on Blender ja els enganxa a la imatge; `test_expert_offline` (finestra de prova sense `tray_is_temporary`) i `test_hidden_export_offline` (el nucli ja deixa fora l'amagat) fallen des d'abans.

## Render Studio 0.31.0 (publicada el 13-12-2026)

Etiqueta `v0.31.0`, [release](https://github.com/moominot/ingetrazo-render-studio/releases/tag/v0.31.0), catàleg propi (`ingetrazo-cataleg`) al dia i petició al catàleg oficial: **`ingelibre/ingetrazo-extensions#644`** (espera el vistiplau del manteniment). Només al repositori de Render Studio: res al nucli. El 13-12 es va avisar en Marco a l'issue #9 (botó tret, fons sincronitzat amb l'estil).

**Pestanya Sortida**
- Grup **Fitxer**: format, qualitat JPEG i «Cel transparent» (amb icona).
- Grup **Capes de post-processat** (icona de capes): diu que, un cop feta la captura, permet retocs ràpids i ajustaments in situ o exportar a PSD. Caselles: **Distàncies**, **Materials**, **Llum** i **Oclusió ambiental** (només PSD), més **Desa un PSD amb aquestes capes**. Cada casella afegeix un render ràpid; el fitxer del retoc és `<imatge>.depth.npz` (claus `depth`, `solid`, `ids`, `names`, `light`). Claus del treball: `depth`, `keep_materials`, `keep_light`, `psd_layers`, `psd_parts` (no `materials`: és la taula de materials del dibuix).
- Les caselles serveixen també amb formats de 16 bits (sense retoc a la finestra, però amb PSD).

**Finestra de la imatge final** (targetes, només les que el render ha guardat)
- **Distància**: boira, **Profunditat de camp** (abans «Desenfocament»: mateix nom que a Càmera), zona nítida, botó Focus (clic a la imatge) i cel nou. `depth_fx.py`.
- **Material**: «Tria», clic a la imatge i to, saturació, exposició i calidesa d'aquell material. `material_fx.py`. El vidre també es pot triar.
- **Llum**: llum directa (ombres), llum de rebot (només Cycles) i reflexos, de 0 a ×2. `light_fx.py`. EEVEE no separa el rebot.
- Per a imatges de més de 3000 px, distàncies i materials es fan a mitja mida; els sliders s'adapten si el retoc és lent. Cycles no denoisa els renders d'una mostra.

**PSD amb capes**: surt del mateix render que la imatge (no hi ha segon render; si falla, torna al segon render de sempre). 16 bits escrit a mà. Visibles: cel (base), vidre (Cycles), emissió, llum directa, de rebot i reflexos (Addició) que apilades donen la imatge exacta. Amagades: oclusió ambiental (Multiply), profunditat i una carpeta de màscares, una per material. El retoc de llum de la finestra reaprofita les quotes del PSD. Provat amb GIMP 3.2 i Blender 5.3 (EEVEE i Cycles).

**Càmera, cel i fons**
- Grup Càmera: botó **Focus** i botó **Auto** (punt focal al mig de la vista); el lliscador del punt focal només es veu quan n'hi ha un. La profunditat de camp vol dir el mateix desenfocament a qualsevol distància (cal tornar a mirar els dibuixos amb valor guardat).
- Cel: les estrelles són darrere els núvols i es reflecteixen a la mar (`night_sky`/`add_clouds`); els núvols de dies tapats són grisos per sota (`cloud_gloom`). `presets.py` ja no atenua les estrelles amb els núvols.
- Fons: check **«Mateix fons que l'estil»** a la targeta Fons (apagat per defecte): el panorama 360° de l'estil del nucli (commit `ecd62c42` de Marco) i el de Render Studio es segueixen en les dues direccions (`style_panorama.py`). **S'ha tret** l'enllaç «Fes servir una foto meva com a fons…» de Horitzó (Marco, avisat, el pot demanar de tornar).
- **Descarregar Blender amb un clic**, Highlights i balanç de blancs en kelvin, i la vista en viu que només envia el que ha canviat (ja eren a `main`).
- Traduccions de les cadenes noves a les 18 llengües (automàtiques, sense revisar per parlants nadius; el lao, el tai, l'àrab i el búlgar, els més dubtosos).

**Proves fetes el 13-12**: 54 proves offline (fallen `test_expert_offline` i `test_hidden_export_offline`, ja fallaven); Blender 5.3 real: cel, profunditat, DoF, treball complet, referències, panorama, HDRI, fons, onades, terra d'ombres. Fallen igual que a la 0.30.5: vidre en viu, llums en treball i sortida en treball.

**Sense provar**: tot dins IngeTrazo amb un model real; la vista prèvia en viu amb aquestes opcions; models grans; imatges de 4000 px de punta a punta; Krita i Photoshop amb el PSD; el vidre amb EEVEE; Highlights combinat amb el retoc; el soroll del rebot amb qualitat esborrany; si el tauler d'Estils del nucli es refresca sol quan Render Studio hi escriu; el sentit del gir del panorama entre Blender i la vista 3D; el gris dels núvols només s'ha vist sobre mar, no amb model i terra.

**Idees pendents**
- Fer el segon «solid» només si hi ha vidre visible.
- Versió ràpida del desenfocament a mida completa en desar (~8 s a 4000 px, 2 GB de memòria), tot i que ara és més ràpid.
- Treure dels locales tres cadenes velles sense ús (`Blur`, el tooltip antic del desenfocament i `Layers`) si es vol netejar.
- Mirar `test_hidden_export_offline` i `test_expert_offline` i les proves de Blender que fallen també a la 0.30.5.

## Peticions obertes (comproveu-ne l'estat abans de fer res)

- Catàleg `ingelibre/ingetrazo-extensions`: **#644** (Render Studio 0.31.0, oberta el 13-12-2026). Les anteriors, fins a la 0.30.5, s'han acceptat.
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
- Desar configuracions amb nom a les finestres de **Materials i Llums** (només hi ha «Vista per defecte»). El panell principal (`user_presets.py`) i l'expert (`layouts.py`) ja en desen amb nom.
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

## Render Studio 360 Tour

- Ja fet a la 0.5.0 (comprovat al codi el 21-12-2026): arbre de zones amb punts reordenables arrossegant, etiquetes 3D amb editor, enllaços manuals i exclosos al diàleg del punt, i un mapa per zona o planta. L'apartat «Pendent (A)» de `docs/PETICIONS.md` d'aquell repositori és d'abans.

## Altres

- L'extensió temporal que instal·lava la traducció catalana ja no cal si la versió d'IngeTrazo instal·lada porta el català (#1497 acceptada).
- Congelacions amb models molt grans: vegeu les notes tècniques i `tools/gc_tune/` (repositori de la Library).
- Esborrany d'incidència no publicat sobre la triangulació de cares al nucli: només és a l'ordinador local.
