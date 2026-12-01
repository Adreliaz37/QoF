# Pilsen Quality-of-Life Plan — Actualización y estudio longitudinal

Revalidación, actualización y extensión del *Pilsen Quality-of-Life Plan* (UIC Great Cities Institute, 2017) con datos públicos del U.S. Census Bureau y del Portal de Datos de la Ciudad de Chicago.

## Estado
| Módulo | Estado | Documento |
|---|---|---|
| Negocios y licencias 2006–2026 (incl. mudanzas) | ✅ primera versión | [`docs/negocios_metodologia_y_hallazgos.md`](docs/negocios_metodologia_y_hallazgos.md) |
| Verificación de indicadores del plan 2017 | ⏳ en curso | — |
| Serie censal 1980–2020/24 (ACS, decenal) | ⏳ en curso | — |
| Segmentación por tract | ⏳ pendiente | — |
| Empleo (LEHD/LODES) y crimen | ⏳ pendiente | — |
| Documento final de diseño editorial | ⏳ pendiente | — |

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
