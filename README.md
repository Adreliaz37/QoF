# Pilsen Quality-of-Life Plan — Actualización y estudio longitudinal

Revalidación, actualización y extensión del *Pilsen Quality-of-Life Plan* (UIC Great Cities Institute, 2017) con datos públicos del U.S. Census Bureau y del Portal de Datos de la Ciudad de Chicago.

## Estado
**Documento principal (inglés, carta vertical, 27 págs.):** [`report/Pilsen_Ten_Years_On_2026.pdf`](report/Pilsen_Ten_Years_On_2026.pdf)

| Módulo | Estado | Scripts | Documento |
|---|---|---|---|
| Negocios y licencias 2006–2026 (incl. mudanzas) | ✅ | 01–03, 16 | [`docs/negocios_metodologia_y_hallazgos.md`](docs/negocios_metodologia_y_hallazgos.md) |
| Censo 2000–2020 y ACS 2006-10 → 2020-24 por área comunitaria (con MOE) | ✅ | 10–12, 15 | Reporte, secciones 01–03 |
| Verificación ("redline") del plan 2017 | ✅ | 13 (+20, 30) | Reporte, sección 09 |
| Tipología de cambio y segmentación por tract | ✅ | 14, 15 | Reporte, sección 04 |
| Empleo y movilidad (LODES 8, 2002–2024) | ✅ | 30 | [`docs/jobs_methods_findings.md`](docs/jobs_methods_findings.md) |
| Seguridad pública 2007–2026 | ✅ | 20 | [`docs/public_safety_methods_findings.md`](docs/public_safety_methods_findings.md) |
| Tecnología, acceso digital y preparación para AI | ✅ primera versión | 12, 15 | Reporte, sección 08 |
| Documento editorial (HTML → PDF) | ✅ v1.0 | 40, 41 | `report/` |
| Adopción de AI en empresas (Census BTOS: EE.UU., Illinois, metro Chicago, sector, tamaño) | ✅ | 50 | Reporte, p. 20 |
| CPS, Health Atlas, Assessor | ⏳ siguiente fase | — | — |

### Reproducir
```
python3 scripts/10_geo_crosswalk.py && python3 scripts/11_census_fetch.py && python3 scripts/12_census_indicators.py
python3 scripts/13_verify_2017_plan.py && python3 scripts/14_tract_segmentation.py && python3 scripts/15_census_figures.py
python3 scripts/01_business_licenses.py && python3 scripts/02_business_moves.py && python3 scripts/16_business_figures_en.py
python3 scripts/20_public_safety.py && python3 scripts/30_lodes_jobs.py
python3 scripts/50_btos_ai.py
python3 scripts/40_build_report.py && node scripts/41_print_pdf.js
```
Requiere `pandas matplotlib shapely scikit-learn` y Playwright (Chromium). Las descargas crudas del censo y LODES no se versionan (se regeneran con los scripts 11 y 30).

## Estructura
```
scripts/        código reproducible (numerado en orden de ejecución)
data/raw/       descargas originales (sin modificar)
data/processed/ datos limpios a nivel establecimiento / tract
outputs/        tablas (CSV) y figuras (SVG/PNG)
docs/           metodología y hallazgos por módulo
```

## Credenciales
El código del censo lee la API key desde la variable de entorno `CENSUS_API_KEY` o desde `~/.config/qof/census_api_key`. **Nunca se guarda en el repositorio.**
