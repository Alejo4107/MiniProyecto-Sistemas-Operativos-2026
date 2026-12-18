# Inventario de evidencias y capturas pendientes

Revisión del 18 de diciembre de 2026, contrastada con `evidencias/` y `evidencias/registros/`.

## 1. Lo que ya existe

| Carpeta | Contenido | Estado |
|---|---|---|
| `01_entorno/` | `docker ps`, `docker compose ps`, dashboard inicial, versión de PostgreSQL, JupyterLab, datos semilla | Correcto |
| `02_reposo/` | htop, docker stats, vmstat, iostat (14 dic) | Correcto |
| `03_estres/` | htop, docker stats, vmstat, dashboard, iostat (14 dic) | Usable, con problemas (ver 2.A y 2.B) |
| `04_entrenamiento/` | salida de épocas, gráficas de pérdida y de CPU/RAM | Correcto como salida del notebook |
| `05_recuperacion/` | htop, docker stats, vmstat, dashboard e `iostat` real (17 dic) | Correcto |
| `06_solo_web/` | HTTP, Query (con `pg_stat_activity`), Insert (con iostat) y Lock (con `pg_stat_activity` y `pg_locks`) | Correcto |
| `07_optimizacion/` | `docker stats` antes y después de `docker update --cpus 0.5 estres_app` | **Inconcluso** (ver 2.C) |
| `registros/` | 39 archivos (vmstat, iostat, docker stats, pg_stat_activity, pg_locks, latencia, comparaciones) | Inventario en la sección 5 del informe E5 |

## 2. Problemas que siguen abiertos

**A. Las capturas de estrés combinado (14 dic) no son del mismo instante.** El dashboard marca CPU 99.3 % y load 9.46, pero `docker stats` muestra `estres_app` y `estres_postgres` en 0.00 % y solo `estres_jupyter` con carga. Hay que repetir htop, docker stats, vmstat, iostat, `pg_stat_activity` y dashboard **en el mismo minuto**.

**B. htop del estrés está en vista de árbol** (`03_estres/01_htop.png`) y no muestra el proceso causante. Recapturar sin árbol (F5) y ordenado por CPU% (F6).

**C. La medida de gestión no demuestra efecto.** Los dos `renice` se hicieron sin carga (`estres_app` en 0.00 %) y, en el segundo, sobre un proceso que ya tenía prioridad 10. En la captura de `07_optimizacion/`, `estres_app` bajó de 106.94 % a 1.24 % con `--cpus 0.5`, pero ese tope permite hasta ~50 %, así que la caída se debe a que la carga terminó. Repetirlo **con ambas cargas activas** y, para el notebook, sobre el contenedor `estres_jupyter` (`--cpus 1.0`).

**D. La memoria no estuvo realmente bajo presión (14 dic).** `cache` de 1.4–2.0 GB (recuperable), swap de ~6.8 MB. El informe lo trata como segundo recurso comprometido; conviene decirlo con cautela.

**E. Query Flood termina con 0 consultas correctas** en ambas tandas, aunque `pg_stat_activity` muestra 20 consultas activas de ~39 s. Revisar `docker logs estres_app` y probar con una duración mayor.

## 3. Capturas que faltan

Todas en **una sola sesión de WSL**, con `date` visible.

| # | Archivo a guardar | Qué debe mostrar | Cómo obtenerla |
|---|---|---|---|
| 1 | `08_simultaneo/01_htop.png`, `02_docker_stats.png`, `03_vmstat.png`, `04_iostat.png`, `05_dashboard.png` | Web + notebook a la vez, todo en el mismo minuto | `scripts/captura_paralela.sh simultaneo 300` con ambas cargas activas |
| 2 | `08_simultaneo/06_pg_stat_activity.png`, `07_pg_locks.png` | PostgreSQL durante la carga conjunta | Consultas SQL del README |
| 3 | `09_solo_notebook/01_docker_stats.png`, `02_htop.png`, `03_vmstat.png` | Línea base del entrenamiento sin carga web | Ejecutar solo el notebook |
| 4 | `07_optimizacion/` (reemplazo) | `docker stats` y `vmstat` antes y después, con carga activa | `python3 scripts/optimizar.py --medida cpus --ventana 60` |

## 4. Después de tomar las capturas

1. Actualizar `INFORME_EVIDENCIAS_BASE.md` e `INFORME_IEEE_BASE.md` (tablas y figuras nuevas).
2. Ejecutar `python3 scripts/construir_informes.py` para regenerar Word y PDF de E4 y E5.
3. Si el video no muestra la ejecución simultánea completa o la optimización aplicada, regrabar esa parte.
