> **Actualización (2 dic 2026):** tras una auditoría independiente se excluyeron las licencias de camiones recolectores de basura (no son locales), se corrigió la regla que mandaba comercios generales a "tiendas de alimentos" y se depuró el indicador de nombres en español. Las cifras de este documento ya reflejan esos cambios; las secciones de detalle pueden contener cifras anteriores, y las vigentes son las de `outputs/tables/biz_*.csv`.

# Pilsen: negocios 2006–2026
### Metodología y hallazgos — Módulo de Economía Local del QoL Plan actualizado

**Área de estudio:** Lower West Side / Pilsen, Área Comunitaria 31 de Chicago, la misma geografía del Plan de Calidad de Vida 2017.
**Periodo:** 2006–2026, con corte anual al 1 de julio. Se toma 2016 como línea base porque fue el año del levantamiento de campo del plan.
**Fecha de extracción:** 1 de diciembre de 2026.

---

## 1. Hallazgos principales

1. **Hay menos negocios, pero 18th St se sostiene.** Los establecimientos fijos con licencia pasaron de **897 en 2016 a 762 en 2026 (−15%)**. La cifra de 2026 es provisional: algunas renovaciones tardías todavía no aparecen. En el corredor de 18th St (Halsted–Damen) la cifra casi no cambió: **158 en 2016 y 158 en 2026**.

2. **La economía se está reconvirtiendo.** Manufactura, mayoreo e industria pasaron de 186 a 127 establecimientos (-59). Restaurantes y cafés pasaron de 109 a 140 (+31). Parte del cambio entre restaurantes y tiendas de alimentos refleja un cambio de etiquetas de actividad en las licencias de la ciudad (2013), por lo que hay que leerlo con un margen de unos ±10 establecimientos.

3. **La rotación es alta, pero no es nueva.** 58% de las ubicaciones con licencia activas hoy (440 de 762) se registraron por primera vez después de 2016; eso incluye cambios de dueño o de cuenta, no solo negocios nuevos. De los negocios de 2016, 36% conserva su licencia en 2026, casi igual que el 38% de los de 2006 que seguía en 2016.

4. **El comercio con identidad mexicana retrocede en 18th St.** En el corredor, la proporción de negocios con nombre comercial en español pasó de alrededor de **26% (2016) a 20% (2026)** (indicador aproximado; se quitaron términos ambiguos como "SALON" o "MI", ver §3.6).

5. **El inventario del plan, diez años después.** De los **199 negocios** que el plan registró a pie en 18th St (Apéndice B):
   - **56 (28%)** siguen en la misma dirección.
   - **14 (7%)** se mudaron, pero siguen en Pilsen.
   - **64 (32%)** cerraron o dejaron de renovar su licencia.
   - **65 (33%)** no tienen licencia municipal que se pueda identificar (bancos, clínicas, despachos y organizaciones que regula el estado o que no requieren licencia).

   De los 134 que sí se pueden verificar, **52% sigue operando en Pilsen**.

6. **Mudanzas: el flujo cambió de dirección.** Entre 2006 y 2026 se identificaron **386 mudanzas**: 144 internas, 119 llegadas y 123 salidas.
   - Las **mudanzas internas bajaron de 100 (2006–2016; 9.1 por año) a 44 (2017–2026; 4.4 por año)**. Moverse dentro del barrio es cada vez menos frecuente; los negocios que dejan su local tienden a cerrar o a salir.
   - **Salidas:** antes del plan, 57% (43 de 75) se iba a áreas del suroeste (New City/Back of the Yards, La Villita, Brighton Park, McKinley Park, Bridgeport y otras; lista completa en §3.8). Después del plan, **38%** (18 de 48). La diferencia es estadísticamente significativa (prueba exacta de Fisher, p = 0.04).
   - **Llegadas:** la proporción que viene de zonas céntricas o del norte (Near West Side, West Town, Loop, Near North, Logan Square, Lincoln Park, Lake View, Near South Side) pasó de 47% (32 de 68) a 59% (30 de 51). **Esta diferencia no es estadísticamente significativa** (p = 0.27): con tan pocos casos no se puede afirmar que cambió.

   La caída de las salidas hacia el suroeste es consistente con un relevo comercial asociado a la gentrificación. Es una hipótesis que hay que contrastar con los datos del censo. Los conteos y las pruebas están en `outputs/tables/biz_moves_flow_tests.csv`.

7. **Expansiones.** 122 veces un negocio con cuenta en Pilsen abrió un local adicional sin cerrar el original.

> **Meta 2017 sin medir:** "Reducir la vacancia en 18th St a 5%" no se puede evaluar con licencias, porque un local sin licencia no siempre está vacío. Para medirla hay que repetir el levantamiento a pie de 2016 con el mismo protocolo. Lo recomiendo como acción del plan actualizado.

---

## 2. Fuentes

| Fuente | Uso | Identificador |
|---|---|---|
| Business Licenses, Ciudad de Chicago | Historial completo de licencias en el Área 31 (23,505 registros, 2002–2026) | `data.cityofchicago.org` · `r5kz-chrr` |
| Business Licenses – Current Active | Validación del corte 2026 | `uupf-x98q` |
| Business Licenses, mismas cuentas fuera del Área 31 | Detectar mudanzas hacia y desde otras zonas (46,483 registros, 1,194 cuentas) | `r5kz-chrr` |
| Límites de Áreas Comunitarias | Mapa | `igwz-8jzy` |
| Pilsen QoL Plan 2017, Apéndice B | Inventario a pie de 18th St, 2016 (GCI) | PDF del plan |

---

## 3. Metodología

### 3.1 Unidad de análisis
Un **establecimiento** es una **cuenta + sitio** (`account_number` + `site_number`), es decir, una entidad comercial operando en una dirección. Un mismo establecimiento puede tener varias licencias a la vez (por ejemplo, alimentos, tabaco y licor), así que contar licencias inflaría la cifra: hoy hay 1,080 licencias activas, pero solo 774 establecimientos fijos.

### 3.2 Qué se cuenta como negocio fijo
Se excluyen las licencias que no implican ocupar un local en Pilsen: vehículos de comida, vendedores ambulantes, eventos especiales, recolectores privados de basura, artistas callejeros, rifas, valet, tiendas pop-up, certificados de aptitud, usuarios de cocinas compartidas, negocios en casa y contratistas de reparación de viviendas.

### 3.3 Cuándo un negocio está activo
- Un establecimiento está activo en la fecha *t* si alguna de sus licencias cubre *t*.
- Se agregan **90 días de gracia** después del vencimiento, porque las renovaciones suelen registrarse tarde.
- Si una licencia fue **cancelada o revocada**, cuenta solo hasta la fecha del cambio de estatus.
- Las licencias de un mismo establecimiento se **unen en periodos continuos** cuando el hueco entre ellas es de un año o menos. Las licencias se renuevan cada dos años; sin esta regla aparecerían cierres y reaperturas que no ocurrieron.
- **Corte anual:** 1 de julio de cada año.

### 3.4 Validación
- El corte de julio 2026 (818) se comparó con el padrón oficial de licencias vigentes al 1 de diciembre de 2026 (774 establecimientos fijos). El **96%** de los vigentes hoy aparece en el corte de julio. La diferencia corresponde a cierres entre julio y diciembre.
- Los cierres por año suben y bajan de forma alterna por el calendario bienal de renovaciones. Por eso la gráfica de aperturas y cierres usa un promedio móvil de 2 años.

### 3.5 Clasificación por giro
Se asignan 10 giros con reglas jerárquicas, aplicadas en este orden, que combinan el tipo de licencia, la actividad declarada y palabras clave del nombre comercial:

1. Bares y entretenimiento
2. Restaurantes
3. Tiendas de alimentos
4. Industria
5. Automotriz
6. Construcción
7. Servicios personales
8. Oficinas
9. Comercio minorista
10. Otros

Antes de 2012 muchos registros son "Limited Business License" sin actividad declarada. Por eso el grupo "Otros / sin clasificar" es mayor en los primeros años (233 en 2006 contra 53 en 2026). **Las comparaciones por giro son más confiables de 2011 en adelante**, y la caída de "Otros" no debe leerse como un cambio real.

### 3.6 Indicador de identidad comercial
Se marca un negocio cuando su nombre comercial contiene acentos o ñ, palabras en español (*taquería, panadería, carnicería, salón de belleza, envíos…*), topónimos mexicanos (*Jalisco, Michoacán, Guerrero…*) o apellidos hispanos frecuentes.

Es un **indicador aproximado** y tiene dos sesgos conocidos:
- Hay negocios latinos con nombre en inglés.
- Algunos artículos ("La", "El") aparecen en nombres que no son de identidad latina.

Sirve para medir **tendencias**, no niveles absolutos.

### 3.7 Seguimiento del inventario de 2016 (Apéndice B)
1. Se extrajeron del PDF las 335 entradas del inventario.
2. Se descartaron residencias, lotes vacíos, locales vacíos, estacionamientos y la estación del CTA. Quedan **199 negocios**; el plan reporta 194, y la diferencia se debe a direcciones con dos giros.
3. Cada negocio se buscó en las licencias de la misma dirección, con una tolerancia de ±4 en el número para cubrir rangos como 1538-1540.
4. Los nombres se compararon por similitud de texto (≥ 0.6, o un nombre contenido en el otro).
5. Si no tiene licencia activa en esa dirección, se buscó el mismo nombre activo en otra dirección de Pilsen; si aparece, se clasifica como **"se mudó"**.

El detalle de cada caso está en `outputs/tables/biz_appendixB_followup.csv`.

### 3.8 Detección de mudanzas
Una **mudanza** se registra cuando:
1. el establecimiento A cierra en una dirección, y
2. **la misma cuenta** abre el establecimiento B en **otra dirección**, entre 120 días antes y 365 días después del cierre de A. La ventana cubre a negocios que abren el nuevo local antes de cerrar el anterior.

Además, se exige:
- **Que no sea una cadena:** se excluyen las cuentas con más de 4 sitios en la ciudad (149 cuentas; por ejemplo, farmacias y bancos).
- **Que sea el mismo negocio:** nombre similar (≥ 0.5) o el mismo tipo principal de licencia. Así no se cuenta como mudanza a un dueño que abre algo distinto.
- **Que sea otra dirección de verdad:** el número y la calle se normalizan, así que "1540 W 18th St" y "1538-1540 W 18th St 1ST" son el mismo lugar. Un cambio de piso o de unidad en el mismo edificio no cuenta.
- **Cada nuevo local se empareja una sola vez:** con el cierre más cercano en el tiempo.

Además, dentro de Pilsen se detectan **mudanzas con nueva cuenta**: el mismo nombre (de 6 caracteres o más) cierra en un lugar y abre en otro dentro de la misma ventana. Son 9 casos de dueños que se reincorporaron al mudarse.

**Clasificación:**
- **Interna:** A y B están en Pilsen. Se distingue si el movimiento fue dentro de 18th St, hacia 18th St o desde 18th St.
- **Salida:** A está en Pilsen y B en otra área de Chicago; se registra el destino.
- **Llegada:** A está en otra área de Chicago y B en Pilsen; se registra el origen.

Las **expansiones** (un local nuevo que abre mientras el anterior sigue abierto) se reportan aparte y no cuentan como mudanzas.

**Grupos de áreas comunitarias** usados para los destinos y orígenes (definidos en `scripts/02_business_moves.py`):
- **Suroeste:** New City, South Lawndale, Brighton Park, McKinley Park, Bridgeport, West Lawn, Clearing, Chicago Lawn, Gage Park, Archer Heights, West Elsdon, Garfield Ridge y North Lawndale.
- **Centro y norte:** Near West Side, West Town, Loop, Near North Side, Logan Square, Lincoln Park, Lake View y Near South Side.

Las proporciones por periodo se comparan con la prueba exacta de Fisher. Los periodos no duran lo mismo (11 años contra casi 10), por lo que las mudanzas internas se reportan también por año.

**Archivos:** `biz_moves.csv` tiene cada mudanza con nombres, direcciones, fechas y coordenadas. `biz_expansions.csv` tiene las expansiones.

### 3.9 Limitaciones
- **Solo aparece lo que tiene licencia municipal.** No aparecen bancos, consultorios médicos y dentales, despachos de abogados, iglesias, escuelas ni organizaciones sin fines de lucro, ni la economía informal (vendedores sin licencia, servicios en casa).
- **Cambio de dueño:** cuando un negocio cambia de dueño, se da de alta una cuenta nueva. Eso cuenta como un cierre y una apertura aunque el local siga igual. La supervivencia medida es la de *la misma entidad comercial*.
- **Mudanzas fuera de Chicago:** las licencias son municipales, así que no se detectan mudanzas a los suburbios.
- **Mudanzas no detectadas:** se pierden las que ocurren con cuenta nueva y nombre distinto, y las que tardan más de un año en reabrir. Las cifras de mudanzas son un **mínimo**.
- **2026:** el año está casi completo, pero algunas renovaciones tardías todavía pueden registrarse.

---

## 4. Archivos y reproducibilidad

Desde la raíz del repo:
```bash
python3 scripts/01_business_licenses.py
```
```bash
python3 scripts/02_business_moves.py
```
```bash
python3 scripts/03_business_figures.py
```
Requiere `pandas` y `matplotlib`. Los datos crudos están en `data/raw/` (el portal se actualiza a diario, así que una nueva descarga puede dar cifras ligeramente distintas).

| Archivo | Contenido |
|---|---|
| `outputs/tables/biz_annual_panel.csv` | Serie anual: total, corredor, aperturas, cierres, % de nombres en español |
| `outputs/tables/biz_sector_by_year*.csv` | Giros por año (Pilsen y 18th St) |
| `outputs/tables/biz_fate_2016_to_2026.csv` | Supervivencia por giro |
| `outputs/tables/biz_cohort_survival.csv` | Supervivencia a 3 y 5 años por año de apertura |
| `outputs/tables/biz_appendixB_followup.csv` | Seguimiento negocio por negocio del inventario 2016 |
| `outputs/tables/biz_moves*.csv` | Mudanzas, destinos, orígenes y serie anual |
| `outputs/figures/F1–F8` | Gráficas y mapa (SVG para diseño, PNG para revisión) |
