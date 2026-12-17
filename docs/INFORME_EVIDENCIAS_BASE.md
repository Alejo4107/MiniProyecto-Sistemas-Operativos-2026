# Informe de evidencias de monitoreo (E5)

> Los valores de este informe se leyeron de las capturas de `evidencias/` y del registro `vmstat_estres.txt`; `n/d` indica un dato que no se midió o que la captura no muestra. Las rutas de imagen son relativas a la carpeta `docs/` del repositorio. Para entregar, exporte este documento a PDF con las imágenes incrustadas.

## Portada

**Servidor de Aplicaciones Bajo Estrés**  
Universidad del Valle · Sede Tuluá · Ingeniería de Sistemas  
Asignatura: Sistemas Operativos · 2026-2  
Integrantes: Jose Emanuel Cuervo Buitrago, Jhon David Ceballos, Yate Alejandro Marin Paez
Docente: Julian Enrique Castro Segura  
Fecha de entrega: 17 de diciembre de 2026

## 1. Objetivo

Documentar visualmente el comportamiento del sistema en reposo, durante la generación de carga, en ejecución simultánea, después de una decisión de gestión y durante la recuperación.

## 2. Entorno de prueba

| Elemento | Configuración observada | Fuente |
|---|---|---|
| Sistema anfitrión | Windows con WSL 2 (equipo `DESKTOP-36132IS`, usuario `alejomarin4107`) | Figura 1 |
| Distribución Linux | WSL 2; la distribución no aparece en las capturas (el script `capturar_escenario.py` la guarda en `entorno.txt`) | No visible |
| CPU lógicas | 4 (`nproc`) | Figura 1 |
| RAM total | 3.8 GiB según `free -h`; 3.83 GiB según htop | Figuras 1 y 7 |
| Swap | 1.0 GiB en `free -h` (Figura 1); 2.00 GiB en htop (Figuras 7, 12 y 17). La configuración cambió entre sesiones de WSL | Figuras 1, 7, 12, 17 |
| Almacenamiento | `/dev/sdd`, 1007 GB, 7.7 GB usados (1 %) | Figura 1 |
| Docker / Compose | Docker Engine con Compose v2 (`docker compose ps`); número de versión no visible | No visible |
| Servicios | Next.js 14 (`estres_app`, puerto 3001), PostgreSQL 16.16 Alpine (`estres_postgres`, puerto 5433), pgAdmin 4 (`estres_pgadmin`, puerto 5050) y JupyterLab (`estres_jupyter`, puerto 8888) | Figuras 1, 2 y 4 |
| Fecha de las pruebas | 14 de diciembre de 2026. Marcas de tiempo visibles: 10:11:03 (reposo) y 14:53:45 (estrés) | Figuras 6 y 13 |
| Duración de las pruebas | Entrenamiento del notebook: 1963.57 s ≈ 32.7 min (salida del notebook). Corridas web configuradas en el panel: 300 s (estrés) y 60 s (recuperación) | Figura 22 |

**Limitación de recursos.** El notebook recomienda 8 GB de RAM como mínimo para la configuración por defecto; el entorno de WSL disponía de 3.83 GiB, por lo que el notebook se ejecutó con `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`.

## 3. Inventario de capturas

### 3.1 Entorno y aplicación

![Figura 1](../evidencias/A1_00_entorno.png)

**Figura 1.** Verificación inicial del entorno (`A1_00_entorno.png`). Muestra los cuatro contenedores activos (`estres_pgadmin`, `estres_app`, `estres_postgres` y `estres_jupyter`, estos dos últimos *healthy*), la red `servidor-bajo-estres_red_estres` y `free -h && nproc && df -h /`: 3.8 GiB de RAM (1.1 GiB usada, 2.7 GiB disponible), 1.0 GiB de swap, 4 CPU y disco de 1007 GB con 1 % de uso.

![Figura 2](../evidencias/A1_00_entorno_actualizado.png)

**Figura 2.** Estado de los servicios con `docker compose ps` (`A1_00_entorno_actualizado.png`). Confirma las imágenes `servidor-bajo-estres-stress-app`, `jupyter/minimal-notebook:latest`, `dpage/pgadmin4:latest` y `postgres:16-alpine`, con los puertos publicados 3001, 8888, 5050 y 5433.

![Figura 3](../evidencias/A1_02_aplicacion.png)

**Figura 3.** Dashboard *Stress Lab* en reposo (`A1_02_aplicacion.png`): CPU 1.7 %, RAM 27.3 %, load average 0.45 (4 núcleos), 0 conexiones activas, 0 en lock wait y latencia de 17 ms. Se ven los cuatro mecanismos con sus parámetros por defecto (20 conexiones, 60 s, 50 000 iteraciones de hash, lote de 5 000 y retención de 500 ms) y contadores en cero.

![Figura 4](../evidencias/A1_03_postgresql.png)

**Figura 4.** Conexión a la base de datos (`A1_03_postgresql.png`): `SELECT version();` ejecutado con `psql` dentro del contenedor devuelve PostgreSQL 16.16 sobre Alpine.

![Figura 5](../evidencias/A1_04_jupyterlab.png)

**Figura 5.** JupyterLab (`A1_04_jupyterlab.png`) con la carpeta `work` y el notebook `training_ai_model.ipynb` disponible, lo que confirma que el volumen `./notebooks` se montó correctamente.

![Figura 6](../evidencias/A1_06_datos_prueba.png)

**Figura 6.** Datos semilla (`A1_06_datos_prueba.png`): `stress_products` = 5 000, `stress_orders` = 500 000, `stress_events` = 0 y `stress_accounts` = 1. El valor 0 en eventos indica que en ese momento no se había ejecutado el Insert Flood.

### 3.2 Reposo

![Figura 7](../evidencias/A2_00_htop_reposo.png)

**Figura 7.** htop en reposo (`A2_00_htop_reposo.png`): CPU por núcleo 5.2 / 2.0 / 4.0 / 4.0 %, load average 0.38 / 0.54 / 0.64, 59 tareas (175 hilos), memoria 777 MB de 3.83 GB, swap 0 K de 2.00 GB y uptime de 00:15:22. Los procesos que más CPU consumen son tareas de `runc` y `containerd`, con 4.0 % o menos.

![Figura 8](../evidencias/A2_01_docker_stats_reposo.png)

**Figura 8.** `docker stats --no-stream` en reposo (`A2_01_docker_stats_reposo.png`, 14 dic 2026 10:11:03): `estres_jupyter` 0.01 % CPU y 142.9 MiB; `estres_pgadmin` 0.05 % y 283.2 MiB; `estres_app` 0.13 % y 56.32 MiB; `estres_postgres` 0.00 % y 36.43 MiB.

![Figura 9](../evidencias/A2_02_vmstat_reposo.png)

**Figura 9.** `vmstat 2 10` en reposo (`A2_02_vmstat_reposo.png`): sin actividad de swap (`si` = `so` = 0), memoria libre cercana a 1.73–1.75 GB, CPU inactiva entre 81 % y 97 % y `wa` en 0 salvo la primera fila (3), que es un promedio desde el arranque.

![Figura 10](../evidencias/A2_03_iostat_reposo.png)

**Figura 10.** `iostat -xz 2` en reposo (`A2_03_iostat_reposo.png`): `%idle` entre 84.72 % y 98.37 %, `%iowait` de 0.00 %. El dispositivo `sdd` solo aparece en un intervalo, con 1 escritura por segundo (6 kB/s) y 0.20 % de utilización.

### 3.3 Estrés

![Figura 11](../evidencias/A2_00_HTOP-estres.png)

**Figura 11.** htop durante el estrés (`A2_00_HTOP-estres.png`): los cuatro núcleos entre 95.1 % y 98.1 %, load average 7.60 / 3.15 / 2.48 (casi el doble de los 4 núcleos), 92 tareas, memoria 1.61 GB de 3.83 GB, swap 0 K y uptime de 00:38:34. La vista de árbol muestra las filas del árbol de `dockerd` y `docker-proxy`; el proceso causante se identifica con docker stats (Figura 12).

![Figura 12](../evidencias/A2_01_DOCKER_STATS-estres.png)

**Figura 12.** `docker stats --no-stream` durante el estrés (`A2_01_DOCKER_STATS-estres.png`, 14 dic 2026 14:53:45): `estres_jupyter` con **118.27 %** de CPU y **2.28 GiB (59.58 %)** de RAM; `estres_pgadmin` 0.11 % y 224 MiB; `estres_app` 0.00 % y 172.2 MiB; `estres_postgres` 0.00 % y 131.7 MiB. Block I/O de Jupyter: 531 MB leídos y 326 MB escritos. En esta captura solo el contenedor de Jupyter presenta carga.

![Figura 13](../evidencias/A2_02_VMSTAT-estres.png)

**Figura 13.** `vmstat` durante el estrés (`A2_02_VMSTAT-estres.png`). Corresponde a la segunda mitad de `vmstat_estres.txt`: cola de ejecución `r` entre 22 y 51, CPU inactiva (`id`) de 0 a 4 % en casi todas las filas, `swpd` creciendo de 748 KB a 6 876 KB y actividad de `so` de hasta 1 292.

![Figura 14](../evidencias/A2_03_STRESS_LAB.png)

**Figura 14.** Dashboard durante el estrés (`A2_03_STRESS_LAB.png`): CPU 99.3 %, RAM 93.2 %, load average 9.46, 0 conexiones activas, 0 en lock wait y latencia de **365 ms**. HTTP Flood (20 conexiones, 300 s, 50 000 iteraciones): 153 respuestas correctas, 32 errores y 36 117 ms promedio. Query Flood (20 conexiones, 300 s): 0 correctas, 40 errores y 175 387 ms promedio. Insert Flood y Lock Contention sin ejecuciones.

![Figura 15](../evidencias/A2_04_iostat_estres.png)

**Figura 15.** `iostat -xz` durante el estrés (`A2_04_iostat_estres.png`). El primer bloque es el promedio acumulado desde el arranque (`%user` 17.74, `%system` 11.60, `%iowait` 7.79) y en `sdd` registra 46.31 lecturas/s (3 667.63 kB/s) y 29.63 % de utilización. Los intervalos siguientes muestran `%user` 55.82–69.59 %, `%system` 24.70–30.28 %, `%iowait` entre 0.00 y 0.13 % y `%idle` desde 0.13 %.

### 3.4 Entrenamiento IA

![Figura 16](../evidencias/entrenamiento_ia.png)

**Figura 16.** Celda 4 del notebook, época 1/3 y comienzo de la 2/3 (`entrenamiento_ia.png`). Cada 10 batches imprime pérdida, RAM del proceso (1.012–1.093 GB), RAM del sistema (43.1–50.3 %) y CPU (0–77.8 %, muestra puntual de `psutil`). Pérdida promedio de la época 1: 2.3123.

![Figura 17](../evidencias/entrenamiento_ia(2).png)

**Figura 17.** Final de la época 2 y época 3 (`entrenamiento_ia(2).png`). Pérdida promedio de la época 2: 2.3136 y de la época 3: 2.3106. Cierre: 3/3 épocas completadas en **1963.57 s**, con pérdida final de 2.3106.

![Figura 18](../evidencias/entrenamiento_ia(3).png)

**Figura 18.** Gráfica de pérdida por época (`entrenamiento_ia(3).png`): 2.3123, 2.3136 y 2.3106. La pérdida casi no varía, por lo que la tarea sirve como carga de cómputo y no como entrenamiento con convergencia.

![Figura 19](../evidencias/entrenamiento_ia(4).png)

**Figura 19.** Gráficas de uso de CPU y RAM del monitor del notebook (`entrenamiento_ia(4).png`), con unas 660 muestras. La CPU oscila entre 0 % y 100 % con picos frecuentes; la RAM del sistema sube de cerca de 31.5 % al inicio a una banda de 44 % a 51.5 %.

### 3.5 Recuperación

![Figura 20](../evidencias/A2_00_htop_recuperacion.png)

**Figura 20.** htop en recuperación (`A2_00_htop_recuperacion.png`): núcleos en 3.3 / 3.3 / 21.2 / 1.3 %, load average 1.02 / 0.89 / 0.83, 69 tareas, memoria 1.56 GB de 3.83 GB y **swap en uso: 300 MB** de 2.00 GB. Uptime de 02:12:14.

![Figura 21](../evidencias/A2_01_docker_stats_recuperacion.png)

**Figura 21.** `docker stats` en recuperación (`A2_01_docker_stats_recuperacion.png`): `estres_jupyter` 27.39 % CPU y 1.098 GiB (28.70 %); `estres_app` 1.74 % y 75.14 MiB; `estres_postgres` 0.47 % y 41.32 MiB; `estres_pgadmin` 0.06 % y 99.3 MiB. Block I/O acumulado de Jupyter: 1.7 GB leídos y 2.42 GB escritos. La captura no incluye hora.

![Figura 22](../evidencias/A2_02_vmstat_recuperacion.png)

**Figura 22.** `vmstat 2 5` en recuperación (`A2_02_vmstat_recuperacion.png`): `swpd` en 391 456 KB (≈ 382 MB), memoria libre ≈ 1.33 GB y CPU inactiva entre 69 % y 97 %. La primera fila (promedio) registra `si` 13 y `so` 335; las demás, 0. La última fila marca `wa` 8.

![Figura 23](../evidencias/A2_03_STRESS_LAB_Recuperacion.png)

**Figura 23.** Dashboard en recuperación (`A2_03_STRESS_LAB_Recuperacion.png`): CPU 10.7 %, RAM 45.4 %, load average 0.85, 0 conexiones activas, 0 en lock wait y latencia de **39 ms**. Los contadores corresponden a otra corrida (60 s): HTTP Flood con 86 correctas, 11 errores y 15 273 ms promedio; Query Flood con 2 correctas, 38 errores y 53 648 ms promedio.

**Archivo duplicado: `A2_04_iostat_recuperacion.png`.** Este archivo es idéntico (mismo hash) a `A2_02_vmstat_recuperacion.png` y muestra `vmstat`, no `iostat`. Por lo tanto **no existe una captura real de iostat en recuperación**; debe tomarse de nuevo (`iostat -xz 2 10`) y reemplazar el archivo.

## 4. Análisis por herramienta

**htop.** En reposo el load average es 0.38 y los núcleos están entre 2 % y 5 %. Durante el estrés los cuatro núcleos quedan entre 95.1 % y 98.1 % y el load average sube a 7.60, cerca del doble de los 4 núcleos lógicos, lo que indica una cola de procesos que espera CPU. En recuperación el load average baja a 1.02, aunque el swap permanece en uso (300 MB). La vista de árbol capturada no deja ver el proceso Python causante; este se identificó con docker stats.

**docker stats.** El contenedor `estres_jupyter` pasa de 0.01 % a 118.27 % de CPU (más de un núcleo completo) y de 142.9 MiB a 2.28 GiB de RAM (59.58 % del límite de 3.827 GiB), por lo que es el principal consumidor. En esa captura `estres_app` y `estres_postgres` están en 0.00 %. En recuperación Jupyter sigue en 27.39 % de CPU y 1.098 GiB, es decir, no volvió al estado de reposo.

**vmstat.** Con `vmstat_estres.txt` (60 muestras, una cada 2 s; 59 útiles al excluir la primera fila, que es el promedio desde el arranque): la cola de ejecución `r` promedia 29.4 y llega a 51; `us` promedia 48.9 % y `sy` 44.5 %; `id` promedia 6.2 %. La memoria libre cae de 686 MB a unos 58 MB en las primeras 15 muestras (≈ 30 s) y el swap empieza a usarse hacia la muestra 18 (`swpd` de 36 KB a 6 876 KB; `so` > 0 en 13 de 59 muestras, máximo 1 292). `si` permanece en 0 y `wa` promedia 0.4 % (máximo 5 %).

**iostat.** En reposo `%iowait` es 0.00 % y `%idle` supera 84 %. En estrés, los intervalos posteriores al promedio acumulado muestran `%iowait` de 0.00–0.13 % y `%idle` de 0.13 % a 64.68 %. El dispositivo `sdd` solo registra actividad apreciable en el bloque acumulado (29.63 % de utilización). El disco no fue el factor limitante.

**Dashboard / PostgreSQL.** La latencia pasó de 17 ms (reposo) a 365 ms (estrés) y volvió a 39 ms (recuperación). El panel marcó 0 conexiones activas y 0 en lock wait en todos los estados. El Query Flood no completó consultas durante el estrés (0 correctas, 40 errores). No hay capturas de `pg_stat_activity` ni de `pg_locks`, de modo que no se puede afirmar qué ocurría dentro de PostgreSQL.

## 5. Archivos TXT

En el repositorio existe **un solo registro de texto**: `vmstat_estres.txt`, con 60 muestras de `vmstat` a intervalos de 2 s (≈ 2 minutos), tomado durante el estrés. La Figura 13 corresponde a su segunda mitad. Se encuentra en `evidencias/registros/vmstat_estres.txt`, sin modificar su contenido (antes estaba en la raíz del repositorio).

No existen registros de texto de `iostat` ni de `docker stats`; solo hay capturas de imagen de ambos. Si se generan en una nueva ejecución, deben identificarse con su fecha y no presentarse como registros históricos.

## 6. Tabla comparativa de resultados

| Estado | CPU (%) | RAM (%) | Load average (1/5/15) | Swap | I/O wait | Conexiones activas | Evidencia |
|---|---:|---:|---|---|---:|---:|---|
| Reposo | 3.8 (htop, promedio de núcleos); 1.7 (dashboard) | 20.3 (777 MB / 3.83 GB); 27.3 (dashboard) | 0.38 / 0.54 / 0.64 | 0 K usado; `si` = `so` = 0 | 0.00 % (iostat); `wa` 0 (vmstat) | 0 (dashboard) | Figuras 3, 7, 8, 9, 10 |
| Estrés | 96.5 (htop, promedio de núcleos); 99.3 (dashboard); `estres_jupyter` 118.27 % | 42.0 (1.61 GB / 3.83 GB); 93.2 (dashboard); `estres_jupyter` 59.58 % | 7.60 / 3.15 / 2.48; 9.46 (dashboard) | `swpd` hasta 6 876 KB; `so` máx. 1 292 (13 de 59 muestras útiles); `si` 0 | `wa` promedio 0.4, máx. 5 (vmstat); 0.00–0.13 (iostat, intervalos) | 0 (dashboard); `pg_stat_activity` n/d | Figuras 11–15 y `vmstat_estres.txt` |
| Recuperación | 7.3 (htop, promedio de núcleos); 10.7 (dashboard) | 40.7 (1.56 GB / 3.83 GB); 45.4 (dashboard) | 1.02 / 0.89 / 0.83; 0.85 (dashboard) | 300 MB usados (htop); `swpd` 391 456 KB (vmstat) | `wa` 3, 0, 0, 0, 8 (vmstat); iostat n/d | 0 (dashboard) | Figuras 20–23 |

Los porcentajes de RAM de htop y del dashboard difieren porque el kernel y la aplicación calculan la memoria usada de forma distinta; en cada celda se indica la fuente.

## 7. Conclusión de monitoreo

**Recurso con mayor presión.** La CPU. En el estrés los cuatro núcleos quedaron entre 95 % y 98 %, el load average llegó a 7.60 sobre 4 núcleos y `vmstat` registró hasta 51 procesos en cola con la CPU inactiva en 0 % en la mayoría de las muestras. Detrás de ella, la memoria: la RAM libre se redujo a unos 58 MB, se activó el swap (`so` hasta 1 292) y `estres_jupyter` llegó a 2.28 GiB (59.58 % del total). El disco no limitó el rendimiento: el I/O wait promedió 0.4 % en `vmstat` y `iostat` mostró 0.00–0.13 % en los intervalos medidos.

**Proceso o contenedor relacionado.** `estres_jupyter` (entrenamiento PyTorch), con 118.27 % de CPU, identificado con `docker stats`. La carga web se refleja en la latencia del dashboard (17 ms en reposo y 365 ms en estrés) y en los resultados de los mecanismos (HTTP Flood con 36 117 ms promedio por petición).

**Recuperación.** Tras detener las cargas, el load average bajó a 1.02, la CPU a 7.3 % y la latencia a 39 ms. Sin embargo, el sistema no volvió exactamente a la línea base: el swap seguía ocupado (300 MB en htop, ≈ 382 MB en `vmstat`) y `estres_jupyter` mantenía 27.39 % de CPU y 1.098 GiB de RAM.

**Limitaciones de las capturas y registros.**

- La captura de docker stats del estrés muestra a `estres_app` y `estres_postgres` en 0.00 %; debe confirmarse si refleja el instante de ejecución simultánea o una fase solo con el notebook.
- Las capturas provienen de sesiones distintas (uptime de 15 min, 38 min y 2 h 12 min; docker stats con horas 10:11 y 14:53), y la configuración de swap cambió entre sesiones (1.0 y 2.00 GiB), por lo que la línea base no es de la misma sesión.
- No hay captura real de `iostat` en recuperación (el archivo existente es un duplicado de `vmstat`).
- No hay capturas de `pg_stat_activity` ni `pg_locks`; Insert Flood y Lock Contention figuran sin ejecuciones.
- No hay corridas aisladas de solo aplicación web ni medición de una decisión de optimización.
- El primer bloque de `iostat` y la primera fila de `vmstat` son promedios desde el arranque y no deben leerse como una muestra puntual.
- La CPU del notebook proviene de `psutil.cpu_percent()`, una muestra puntual sin intervalo fijo, por lo que se ve irregular (0 % a 100 %).
- Versiones de Docker y Compose y la distribución Linux no son visibles en las capturas.
- La RAM de WSL (3.83 GiB) está por debajo de los 8 GB recomendados en el enunciado.

## 7.1 Cómo completar lo pendiente con los scripts del repositorio

Cada pendiente se cierra con una ejecución real; los scripts solo guardan la salida de las herramientas, no la modifican:

| Pendiente | Comando | Archivos que genera |
|---|---|---|
| iostat en recuperación (reemplaza el duplicado) | `python3 scripts/capturar_escenario.py recuperacion --duracion 60` | `iostat.txt`, `vmstat.txt`, `docker_stats.txt`, `latencia.csv` |
| Solo aplicación web (cada mecanismo) | `python3 scripts/capturar_escenario.py web --duracion 120` con el mecanismo activo en el panel | todos, más `pg_activity.txt` (`pg_stat_activity` y `pg_locks`) |
| Solo notebook | `python3 scripts/capturar_escenario.py notebook --duracion 120` | ídem |
| Simultáneo con `pg_stat_activity` | `python3 scripts/capturar_escenario.py simultaneo --duracion 300` | ídem |
| Optimización antes/después | `python3 scripts/optimizar.py --medida cpus --ventana 60` (o `renice`, `memoria`) | `antes_*`, `despues_*`, `comparacion.md` |
| Distribución Linux y versiones de Docker/Compose | incluido en cada captura | `entorno.txt` |
| Tablas min/máx/promedio | `python3 scripts/resumen_metricas.py evidencias/registros/<carpeta>` | salida Markdown lista para pegar |

## 8. Anexos

- `vmstat_estres.txt` (original, sin modificar): 60 muestras de `vmstat 2 60` durante el estrés.
- No existen otros `.txt` de las pruebas del 14 de diciembre. Las capturas nuevas que se generen con `scripts/capturar_escenario.py` quedan en `evidencias/registros/` con su fecha.

Exporte el documento final a PDF y compruebe que todas las imágenes y pies de figura sean legibles.
