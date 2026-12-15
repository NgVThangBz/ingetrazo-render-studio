# Estudi: l'extensió «Filament Preview» (tercers) i la vista prèvia ràpida d'IngeTrazo

Data: 15-12-2026. Només lectura: s'ha baixat `filament_preview.py` (2.278 línies, 88 KB, GPL-3.0, repo `arthurarquitetoamb/extension-ingetrazo-filament-preview`, creat el 15-12) a una carpeta d'esborranys i s'ha llegit sense executar-la. No s'ha tocat cap repo ni programa instal·lat. No s'ha provat Filament ni l'extensió: tot el que es diu del seu comportament surt de llegir el codi.

## 1. Què fa l'extensió

Un sol fitxer, tres peces:

1. **Exportador glTF propi** (`collect_triangles` + `write_glb`, ~1.100 línies): recorre grups/cares, tria colors, textura i alfa, retalla amb talls de secció i escriu un `.glb` amb càmera i llums.
2. **Instal·lador** (`install_filament`): baixa de `api.github.com/repos/google/filament/releases/latest` el primer `.tgz` que contingui «windows»/«linux»/«macos» i el desempaqueta a `%APPDATA%\ingetrazo\filament_vendor`.
3. **Panell** (`FilamentPreviewWidget`, `FilamentPreviewTool`, `setup`): botons «Open preview», «Export GLB», «Install Filament», una llista informativa de capes. Obre el `gltf_viewer` de Filament (una **finestra externa**, procés a part) amb `--settings` en un JSON.

### Ho fa bé
- Secció amb tapa ben feta: retall exacte Sutherland-Hodgman per pla/caixa, contorns tancats, forats per paritat d'imbricació, ear-clipping amb ponts als forats, tapa amb **patró de ratllat per capa** (inclou ratllat generat en PNG). És la idea més original.
- Triangulació per ear-clipping (cares còncaves) i normals suavitzades via `formats.meshexport.SmoothNormals`.
- Textures: detecta el format per bytes, no per extensió; converteix WebP/TIFF/BMP a PNG; si no pot, deixa només el color. Alfa PNG → `MASK` (retall, també per a ombres).
- Càmera → node glTF amb quaternió; llums de `plugin_data["render_studio"]["lights"]` → `KHR_lights_punctual` (spot amb cons mig-angle, rotació correcta) i també al JSON de settings; ombra de sol de `viewport._sun_dir_now`; cel/boira/SSAO del `display_style`.
- Defensiu: gairebé tot dins `try/except`; si no troba el visor, escriu el `.glb` i ho diu. Comprova rutes `../` abans de `extractall`.
- Codi carregable sense Qt (imports opcionals), `Tool`/`ExtensionApp`/`setup(app)` amb *fallback*.

### Què és fràgil o insegur
**Seguretat**
- **Baixada de binaris sense cap verificació**: ni checksum, ni signatura, ni versió fixada (`releases/latest`, pot canviar sota els peus). Es baixa i es desempaqueta un executable que després es llança. Només hi ha HTTPS de GitHub. És la pitjor peça.
- **Mida**: el primer asset «windows» de la release actual (v1.82.0) és `filament-v1.82.0-windows.tgz` de **~833 MB** (Linux 73 MB, macOS 44 MB). Conté tot el SDK, no només el visor; s'extreu tot (`extractall`) a la carpeta d'usuari.
- `extractall` només es protegeix contra `../`: no filtra enllaços simbòlics/durs ni permisos (cal `filter="data"`); els membres es validen però després s'extreu sense filtre.
- **`find_viewer` obre `PATH`** per `gltf_viewer`/`filament_viewer` i `FILAMENT_VIEWER`: qualsevol binari amb aquest nom es llança.
- Escriu a la **carpeta personal**: `~/ingetrazo_preview.glb`, `~/ingetrazo_filament_settings.json`, `~/ingetrazo_preview_<ts>.glb` (aquests últims **mai s'esborren**, un per captura; un model gran = centenars de MB acumulant-se). Nom fix: dues sessions o dos documents es trepitgen. Informació del projecte (rutes de textures) hi queda embeguda.
- **Cap enviament de dades de l'usuari a la xarxa** (només les dues peticions de baixada, amb `User-Agent: IngeTrazo`). Bé.
- Fil de baixada comparteix `state` sense bloqueig (benigne), `daemon=True`: tancar el programa a mig descomprimir deixa una carpeta mig feta que `find_viewer` seguirà donant per bona.

**Robustesa**
- Captura d'imatge: **espera fixa de 8 s** i `screen.grabWindow(hwnd)` d'una finestra d'un altre procés (només Windows; si està tapada o minimitzada surt negra o buida); retalla els «320 px» de la barra lateral a ull. No és una captura fiable.
- `_extra_light` no s'assigna mai (codi mort); duplicats: el registre de materials es construeix dues cops; `import math` repetit dins funcions; `except Exception: pass` per tot arreu → errors silenciosos (la secció sencera s'omet si falla un `try`).
- Materials per **adivinació de cadenes**: «metal», «mirror», «vidro», «espelho», «glass» al nom/acabat; el color de la cara s'empara amb el «registre» de materials amb distància 0,35 («nearest colour»). El metall és 0,9 fix; **vidre = només alfa BLEND amb rugositat 0,15**, sense transmissió/IOR; sense mapes de rugositat/metall/normal/emissiu/cobertura (`clearcoat`, etc.).
- Temps real? No: cada «Open preview» **reexporta tot** en Python pur (cap cache, cap instanciació de components, cap export incremental, `face_key` amb tots els vèrtexs d'una cara per deduplicar → memòria). El retall de secció recorre tots els triangles en Python per cada pla. En un model de 500k cares això són minuts i GB.
- Llums: `intensitat = power * 100` i `range = 10 m` arbitraris; sense àrea/sol/HDRI de Render Studio; llums sense equivalència a Blender (les imatges no coincidiran amb el render).
- `settings` del visor depenen de noms interns (`viewport._sun_dir_now`, `display_style.*`): trencadís entre versions; s'ha provat només a IngeTrazo 0.6.5.1 (el nucli actual és un altre).
- UI: panell amb un `QLabel` d'estat, text en anglès, sense `tr()`, sense guia d'estil; `_scene()`/`_viewport_now()` van a `__main__` (globals); botó «Update layer hatches» només refresca etiquetes. El mètode `_image` no té cap botó (codi inabastable).
- El visor és el **`gltf_viewer` de mostra de Filament** (aplicació d'exemple amb la seva interfície ImGui, no una biblioteca): no té API per rebre càmera ni escena en viu; cada canvi → tancar i tornar a llançar el procés.

## 2. Comparació amb el que ja té IngeTrazo / Render Studio

| Aspecte | Filament Preview | Nucli + Render Studio |
|---|---|---|
| Exportador glTF | 1.100 línies pròpies, en Python pur | `formats/gltf.py` (845 l.): PBR amb mapes de rugositat/metall/normal, `KHR_materials_transmission/ior/clearcoat/specular/sheen/emissive_strength`, textures incrustades, **instàncies**, geolocalització, **cache per peces** (`cached_pieces`, `last_export`) i a Render Studio `fast_export.py` + delta glb |
| Materials | cadenes + color aproximat | especificacions de material reals (`materials.py`, `pbr.py`, mapes, estand-in, plantes) |
| Vidre / mirall / metall | alfa + metal 0,9 | transmissió+IOR (vidre), valors PBR reals; al Blender, nodes complets |
| Llums | punctual aproximades | llums de Render Studio al Blender amb física pròpia |
| Secció | **tapa + ratllat** al glTF (original) | `section.py`/`section_panel.py` (306+483 l.) i `core/cut_plane.py`/`live_cut.py` |
| Càmera | quaternió des de `camera` | `view_camera.py`, ja sincronitzada amb el 3D |
| Vista en viu | finestra externa | `live.py`: Blender obert (EEVEE) integrat a la finestra de previsualització; moure càmera 3–4 fps, repòs 0,3 s; actualitza només el que canvia (P9: 1,6 s en un model de 77 MB) |
| Visor del nucli | — | OpenGL propi (estil/ombres de croquis, `core/style.py`); no és PBR/IBL |

**Duplicat:** gairebé tot l'exportador (geometria, textures, normals, triangulació, càmera, llums, secció) ja existeix i és millor al nucli. **El que aporta de nou, de debò:**
1. **Un motor de temps real PBR** (IBL + ombres + SSAO + boira) a taxes de 30–60+ fps: és la peça que falta al pla de millora (`docs/preview-plan.md`: el límit de 3–4 fps és el cost fix d'EEVEE per imatge a Blender `-b`).
2. Tapes de secció amb ratllat i forats (idea reaprofitable).
3. Finestra **externa** (inconvenient: no es pot integrar a la finestra de previsualització ni al 3D).

**Cost i qualitat esperats (sense mesurar):** un `.glb` ben fet per `save_glb` amb Filament deixaria navegar models mitjans a >30 fps, qualitat de «viewer de producte» (PBR, ombra de sol, IBL, SSAO). Sense GI ni reflexos de pantalla reals ni materials procedimentals de Blender (herba, aigua, núvols, plantes del Render Studio): **no s'assembla al render final**, i això contradiu l'objectiu «navegar semblant al render final» (`ingetrazo-render-navigation-goal`).

## 3. Viabilitat i opcions

**Llicència.** El nucli és GPL-3.0 (LICENSE v3, capçaleres `SPDX GPL-3.0-or-later`) i Render Studio també GPL-3.0; l'extensió és GPL-3.0-or-later: **compatible**, es pot copiar codi mantenint l'avís de copyright i l'autoria (Arthur and contributors) i indicant l'origen. Filament és Apache-2.0 (compatible amb GPLv3); com que només s'hi executa un binari separat, no hi ha problema de llicència. (No s'ha revisat jurídicament; és lectura del que diuen els fitxers.)

| Opció | Què és | Esforç | Valoració |
|---|---|---|---|
| **A. Ignorar-la** | No fer res | 0 | Segura, però perd l'idea de la tapa de secció i la pregunta del temps real |
| **B. Aprofitar-ne idees/codi** | Portar la tapa de secció amb ratllat i el càlcul de llums/càmera a `section.py`/exportador del nucli, amb proves | **S–M** | Alta rendibilitat, risc baix; cal comparar abans amb `section.py` |
| **C. Filament com a motor opcional** | Render Studio genera el glb amb `save_glb` (cache incremental) i llança `gltf_viewer` | **M** | Reutilitza el nostre exportador (no el seu). Però: finestra externa, 833 MB a Windows, `gltf_viewer` no és API, relança a cada canvi; cal gestionar descàrrega verificada |
| **D. Visor integrat** | Qt Quick 3D (PBR, ombres, IBL, importador glTF en execució; ve amb PySide6 Addons) dins la finestra de previsualització, alimentat pel mateix glb; o QRhi/OpenGL propi | **L** (Quick 3D: prototip M; QRhi propi: XL) | Cap descàrrega, integrat, un sol procés; cal verificar mida de l'Addons, rendiment amb milions de cares i que `RuntimeLoader` suporti les extensions KHR que usem |
| **E. Millorar EEVEE en viu** | Les fases P0–P8 de `docs/preview-plan.md` (viewport interactiu, clay, adaptatiu) | M–L | No toca res nou, manté «semblant al final» |

## 4. Pros/contres, riscos i recomanació

**Pros d'un motor PBR en temps real:** navegació fluida, ombra i IBL immediats, previsualització per a presentar. **Contres:** dos pipelines de materials i d'imatge (un acabarà no coincidint amb Blender), manteniment, mides, i la seguretat del binari.

**Riscos:** (1) seguretat de la baixada → si algun dia es baixa un binari: versió fixada, SHA-256 publicat al nostre repo, descàrrega temporal verificada abans d'extreure, `tarfile` amb `filter="data"`, mai `PATH`, mai `latest`; (2) mida: 833 MB a Windows és inacceptable com a baixada d'un clic → es podria només extreure el visor, però no hi ha binari «només visor» oficial (cal construir-lo nosaltres); (3) plataformes: `gltf_viewer` a macOS/Linux, i captura de finestra només Windows; (4) divergència visual respecte al render final.

**Recomanació:** **A+B per a l'extensió** (no la integrem ni en recomanem la instal·lació automàtica tal com és; sí portem el que val la pena: tapa de secció) **i, per al temps real, fer un petit prototip del camí D amb Qt Quick 3D** alimentat per `save_glb` i el cache incremental (de 2–3 dies), mesurar fps/qualitat amb el model gran de proves, i decidir contra l'opció E. No fer l'opció C: sumaria la pitjor part de cada món (binari gran + finestra externa + Python lent).

**Preguntes obertes**
1. El que vols és *navegar fluid* (importa fps) o *semblar-se al render final* (importa la fidelitat)? Els dos són difícilment compatibles amb un motor diferent de Blender.
2. T'és acceptable una finestra externa o una descàrrega gran per a una vista prèvia opcional, o només quelcom integrat i sense baixades?
3. Vols que la secció amb tapa i ratllat (de l'extensió) es porti al nucli/Render Studio encara que no hi hagi motor nou?
