# Inventario de evidencias y capturas pendientes

Estado revisado mirando cada imagen de `evidencias/` (no solo los textos de los informes). Fecha de la revisión: 17 de diciembre de 2026.

## 1. Lo que ya existe (23 capturas + 1 TXT)

| Carpeta | Archivos | Estado |
|---|---|---|
| `01_entorno/` | `docker ps`, `docker compose ps`, dashboard inicial, versión de PostgreSQL, JupyterLab, datos semilla | Correcto |
| `02_reposo/` | htop, docker stats (10:11:03), vmstat, iostat | Correcto |
| `03_estres/` | htop, docker stats (14:53:45), vmstat, dashboard, iostat | **Usable, con problemas** (ver 2.A) |
| `04_entrenamiento/` | salida de épocas 1–2 y 2–3, gráfica de pérdida, gráfica CPU/RAM | Correcto como salida del notebook; no indica qué carga web corría a la vez |
| `05_recuperacion/` | htop, docker stats, vmstat, dashboard | **Falta el `iostat`** |
| `registros/` | `vmstat_estres.txt` (60 muestras) | Único TXT; faltan los demás |

## 2. Problemas detectados al mirar las capturas

**A. Las capturas de estrés no son del mismo instante.**
- El dashboard (`03_estres/04_dashboard.png`) muestra CPU 99.3 %, load 9.46 y el HTTP Flood con 153 respuestas.
- Pero `docker stats` (`03_estres/02_docker_stats.png`) muestra `estres_app` en **0.00 %** y `estres_postgres` en **0.00 %**; solo `estres_jupyter` tiene carga (118.27 %).
- htop muestra los 4 núcleos al 95–98 %, es decir, mucho más que el ~1.2 núcleos que suma Docker.
- Conclusión: cada captura se tomó en un momento distinto. Hay que volver a tomar htop, docker stats, vmstat y dashboard **en el mismo minuto**.

**B. htop está en vista de árbol** (`03_estres/01_htop.png`): solo se ven `dockerd` y `docker-proxy`; no aparece el proceso que consume la CPU. Hay que recapturarlo sin árbol (F5) y ordenado por CPU% (F6).

**C. Línea base de otra sesión.** Reposo (uptime 15 min, swap 1.0 GiB en `free -h`), estrés (38 min) y recuperación (2 h 12 min) son sesiones de WSL distintas, y la recuperación no tiene hora.

**D. La memoria no estuvo realmente bajo presión.** En `03_estres/03_vmstat.png` la columna `free` baja a ~60 MB, pero `cache` es de 1.4–2.0 GB (memoria recuperable). htop marca 1.61 GB de 3.83 GB usados y el swap llegó solo a ~6.8 MB. El informe E5 y el artículo IEEE dicen que la memoria fue el segundo recurso bajo presión; esa afirmación es débil y conviene reformularla.

**E. Query Flood falla siempre:** 0 correctas y 40 errores (300 s), y 2 correctas y 38 errores (60 s). No es un fallo puntual. Revisar `docker compose logs postgres` durante la prueba.

**F. Insert Flood y Lock Contention nunca se ejecutaron** (contadores en 0 en todas las capturas del dashboard).

## 3. Capturas que faltan

Hacerlas todas en **una sola sesión de WSL** (sin reiniciar), con `date` visible en cada terminal. Con `python3 scripts/capturar_escenario.py <escenario> --duracion N` se generan además los TXT.

| # | Archivo a guardar | Qué debe mostrar | Cómo obtenerla |
|---|---|---|---|
| 1 | `05_recuperacion/05_iostat.png` | `iostat` real en recuperación | `iostat -xz 2 10` |
| 2 | `06_solo_web/01..04_dashboard_<mecanismo>.png` | Dashboard con cada mecanismo activo por separado (HTTP, Query, Insert, Lock) | Iniciar uno, esperar 60 s, capturar |
| 3 | `06_solo_web/05_docker_stats.png` y `06_htop.png` | Qué contenedor sube con la carga web (sin notebook) | `docker stats`; htop sin árbol, orden CPU% |
| 4 | `06_solo_web/07_pg_stat_activity.png` y `08_pg_locks.png` | Sesiones y bloqueos durante Query, Insert y Lock | Consultas SQL del README |
| 5 | `07_solo_notebook/01_docker_stats.png`, `02_htop.png`, `03_vmstat.png` | Línea base del entrenamiento sin carga web | Ejecutar solo el notebook |
| 6 | `08_simultaneo/01_htop.png`, `02_docker_stats.png`, `03_vmstat.png`, `04_iostat.png`, `05_dashboard.png` | Web + notebook a la vez, **todo tomado en el mismo minuto**, con `estres_app` y `estres_postgres` con carga | `capturar_escenario.py simultaneo --duracion 300` |
| 7 | `08_simultaneo/06_pg_stat_activity.png`, `07_pg_locks.png` | Estado de PostgreSQL durante la carga conjunta | Consultas SQL del README |
| 8 | `09_optimizacion/01_antes_docker_stats.png`, `02_antes_vmstat.png`, `03_comando_aplicado.png`, `04_despues_docker_stats.png`, `05_despues_vmstat.png` | La medida de gestión y su efecto medido | `python3 scripts/optimizar.py --medida cpus --ventana 60` |
| 9 | `03_estres/` (reemplazo) | htop sin árbol, y docker stats + vmstat + dashboard del mismo instante | Si se repite el punto 6, estas se pueden sustituir por las de `08_simultaneo/` |

## 4. TXT que faltan en `evidencias/registros/`

`iostat`, `docker stats`, `pg_stat_activity` y `pg_locks`, además de `vmstat`, para cada escenario. Los genera `scripts/capturar_escenario.py` en `evidencias/registros/<escenario>_<fecha>/`.

## 5. Después de tomar las capturas

1. Actualizar `INFORME_EVIDENCIAS_BASE.md` e `INFORME_IEEE_BASE.md`: quitar los `n/d`, añadir las figuras nuevas y corregir la conclusión sobre memoria (punto 2.D).
2. Volver a exportar los PDF y Word de E4 y E5.
3. Si el video no muestra la optimización aplicada, agregar esa escena o regrabar esa parte.
