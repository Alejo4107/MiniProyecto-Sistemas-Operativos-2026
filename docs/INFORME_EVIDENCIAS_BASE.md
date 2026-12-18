# Informe de evidencias de monitoreo (E5)

> Los valores de este informe se leyeron de las capturas de `evidencias/` y de los registros de `evidencias/registros/`; `n/d` indica un dato que no se midió o que la captura no muestra.

## Portada

**Servidor de Aplicaciones Bajo Estrés**  
Universidad del Valle · Sede Tuluá · Ingeniería de Sistemas  
Asignatura: Sistemas Operativos · 2026-2  
Integrantes: Jose Emanuel Cuervo Buitrago, Jhon David Ceballos, Yate Alejandro Marin Paez
Docente: Julian Enrique Castro Segura  
Fecha de entrega: 18 de diciembre de 2026

## 1. Objetivo

Documentar visualmente el comportamiento del sistema en reposo, durante la generación de carga de cada mecanismo por separado y durante el entrenamiento del notebook, después de una decisión de gestión y durante la recuperación.

**Alcance del escenario simultáneo:** la ejecución de la aplicación web junto con el entrenamiento de IA se intentó durante el desarrollo, pero el equipo sufrió un bloqueo severo y no se conservó una captura sincronizada completa de las métricas. Se decidió no repetir el escenario. Por ello, este informe no presenta las capturas existentes como prueba sincronizada de ambas cargas activas. La limitación y el criterio de cierre se detallan en [CIERRE_FINAL.md](CIERRE_FINAL.md).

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
| Fecha de las pruebas | 14 de diciembre de 2026 (reposo, estrés combinado, recuperación; marcas de tiempo visibles 10:11:03 y 14:53:45) y 17 de diciembre de 2026 (reposo con registros, mecanismos aislados, recuperación y medida de gestión; registros `.txt` con hora) | Figuras 8 y 12; `evidencias/registros/` |
| Duración de las pruebas | Entrenamiento del notebook: 1963.57 s ≈ 32.7 min (salida del notebook). Corridas web configuradas en el panel: 300 s (estrés combinado) y 60 s (recuperación y mecanismos aislados) | Figuras 17, 23 y 25–31 |

**Limitación de recursos.** El notebook recomienda 8 GB de RAM como mínimo para la configuración por defecto; el entorno de WSL disponía de 3.83 GiB, por lo que el notebook se ejecutó con `IMG_SIZE = 750`, `BATCH_SIZE = 1` y `num_workers = 0`.

## 3. Inventario de capturas

### 3.1 Entorno y aplicación

![Figura 1](../evidencias/01_entorno/01_docker_ps_recursos.png)

**Figura 1.** Verificación inicial del entorno (`01_entorno/01_docker_ps_recursos.png`). Muestra los cuatro contenedores activos (`estres_pgadmin`, `estres_app`, `estres_postgres` y `estres_jupyter`, estos dos últimos *healthy*), la red `servidor-bajo-estres_red_estres` y `free -h && nproc && df -h /`: 3.8 GiB de RAM (1.1 GiB usada, 2.7 GiB disponible), 1.0 GiB de swap, 4 CPU y disco de 1007 GB con 1 % de uso.

![Figura 2](../evidencias/01_entorno/02_docker_compose_ps.png)

**Figura 2.** Estado de los servicios con `docker compose ps` (`01_entorno/02_docker_compose_ps.png`). Confirma las imágenes `servidor-bajo-estres-stress-app`, `jupyter/minimal-notebook:latest`, `dpage/pgadmin4:latest` y `postgres:16-alpine`, con los puertos publicados 3001, 8888, 5050 y 5433.

![Figura 3](../evidencias/01_entorno/03_dashboard_inicial.png)

**Figura 3.** Dashboard *Stress Lab* en reposo (`01_entorno/03_dashboard_inicial.png`): CPU 1.7 %, RAM 27.3 %, load average 0.45 (4 núcleos), 0 conexiones activas, 0 en lock wait y latencia de 17 ms. Se ven los cuatro mecanismos con sus parámetros por defecto (20 conexiones, 60 s, 50 000 iteraciones de hash, lote de 5 000 y retención de 500 ms) y contadores en cero.

![Figura 4](../evidencias/01_entorno/04_postgresql_version.png)

**Figura 4.** Conexión a la base de datos (`01_entorno/04_postgresql_version.png`): `SELECT version();` ejecutado con `psql` dentro del contenedor devuelve PostgreSQL 16.16 sobre Alpine.

![Figura 5](../evidencias/01_entorno/05_jupyterlab.png)

**Figura 5.** JupyterLab (`01_entorno/05_jupyterlab.png`) con la carpeta `work` y el notebook `training_ai_model.ipynb` disponible, lo que confirma que el volumen `./notebooks` se montó correctamente.

![Figura 6](../evidencias/01_entorno/06_datos_semilla.png)

**Figura 6.** Datos semilla (`01_entorno/06_datos_semilla.png`): `stress_products` = 5 000, `stress_orders` = 500 000, `stress_events` = 0 y `stress_accounts` = 1. El valor 0 en eventos indica que en ese momento no se había ejecutado el Insert Flood.

### 3.2 Reposo

![Figura 7](../evidencias/02_reposo/01_htop.png)

**Figura 7.** htop en reposo (`02_reposo/01_htop.png`): CPU por núcleo 5.2 / 2.0 / 4.0 / 4.0 %, load average 0.38 / 0.54 / 0.64, 59 tareas (175 hilos), memoria 777 MB de 3.83 GB, swap 0 K de 2.00 GB y uptime de 00:15:22. Los procesos que más CPU consumen son tareas de `runc` y `containerd`, con 4.0 % o menos.

![Figura 8](../evidencias/02_reposo/02_docker_stats.png)

**Figura 8.** `docker stats --no-stream` en reposo (`02_reposo/02_docker_stats.png`, 14 dic 2026 10:11:03): `estres_jupyter` 0.01 % CPU y 142.9 MiB; `estres_pgadmin` 0.05 % y 283.2 MiB; `estres_app` 0.13 % y 56.32 MiB; `estres_postgres` 0.00 % y 36.43 MiB.

![Figura 9](../evidencias/02_reposo/03_vmstat.png)

**Figura 9.** `vmstat 2 10` en reposo (`02_reposo/03_vmstat.png`): sin actividad de swap (`si` = `so` = 0), memoria libre cercana a 1.73–1.75 GB, CPU inactiva entre 81 % y 97 % y `wa` en 0 salvo la primera fila (3), que es un promedio desde el arranque.

![Figura 10](../evidencias/02_reposo/04_iostat.png)

**Figura 10.** `iostat -xz 2` en reposo (`02_reposo/04_iostat.png`): `%idle` entre 84.72 % y 98.37 %, `%iowait` de 0.00 %. El dispositivo `sdd` solo aparece en un intervalo, con 1 escritura por segundo (6 kB/s) y 0.20 % de utilización.

### 3.3 Estrés

![Figura 11](../evidencias/03_estres/01_htop.png)

**Figura 11.** htop durante el estrés (`03_estres/01_htop.png`): los cuatro núcleos entre 95.1 % y 98.1 %, load average 7.60 / 3.15 / 2.48 (casi el doble de los 4 núcleos), 92 tareas, memoria 1.61 GB de 3.83 GB, swap 0 K y uptime de 00:38:34. La vista de árbol muestra las filas del árbol de `dockerd` y `docker-proxy`; el proceso causante se identifica con docker stats (Figura 12).

![Figura 12](../evidencias/03_estres/02_docker_stats.png)

**Figura 12.** `docker stats --no-stream` durante el estrés (`03_estres/02_docker_stats.png`, 14 dic 2026 14:53:45): `estres_jupyter` con **118.27 %** de CPU y **2.28 GiB (59.58 %)** de RAM; `estres_pgadmin` 0.11 % y 224 MiB; `estres_app` 0.00 % y 172.2 MiB; `estres_postgres` 0.00 % y 131.7 MiB. Block I/O de Jupyter: 531 MB leídos y 326 MB escritos. En esta captura solo el contenedor de Jupyter presenta carga.

![Figura 13](../evidencias/03_estres/03_vmstat.png)

**Figura 13.** `vmstat` durante el estrés (`03_estres/03_vmstat.png`). Corresponde a la segunda mitad de `vmstat_estres.txt`: cola de ejecución `r` entre 22 y 51, CPU inactiva (`id`) de 0 a 4 % en casi todas las filas, `swpd` creciendo de 748 KB a 6 876 KB y actividad de `so` de hasta 1 292.

![Figura 14](../evidencias/03_estres/04_dashboard.png)

**Figura 14.** Dashboard durante el estrés (`03_estres/04_dashboard.png`): CPU 99.3 %, RAM 93.2 %, load average 9.46, 0 conexiones activas, 0 en lock wait y latencia de **365 ms**. HTTP Flood (20 conexiones, 300 s, 50 000 iteraciones): 153 respuestas correctas, 32 errores y 36 117 ms promedio. Query Flood (20 conexiones, 300 s): 0 correctas, 40 errores y 175 387 ms promedio. Insert Flood y Lock Contention sin ejecuciones.

![Figura 15](../evidencias/03_estres/05_iostat.png)

**Figura 15.** `iostat -xz` durante el estrés (`03_estres/05_iostat.png`). El primer bloque es el promedio acumulado desde el arranque (`%user` 17.74, `%system` 11.60, `%iowait` 7.79) y en `sdd` registra 46.31 lecturas/s (3 667.63 kB/s) y 29.63 % de utilización. Los intervalos siguientes muestran `%user` 55.82–69.59 %, `%system` 24.70–30.28 %, `%iowait` entre 0.00 y 0.13 % y `%idle` desde 0.13 %.

### 3.4 Entrenamiento IA

![Figura 16](../evidencias/04_entrenamiento/01_salida_epocas_1_2.png)

**Figura 16.** Celda 4 del notebook, época 1/3 y comienzo de la 2/3 (`04_entrenamiento/01_salida_epocas_1_2.png`). Cada 10 batches imprime pérdida, RAM del proceso (1.012–1.093 GB), RAM del sistema (43.1–50.3 %) y CPU (0–77.8 %, muestra puntual de `psutil`). Pérdida promedio de la época 1: 2.3123.

![Figura 17](../evidencias/04_entrenamiento/02_salida_epocas_2_3.png)

**Figura 17.** Final de la época 2 y época 3 (`04_entrenamiento/02_salida_epocas_2_3.png`). Pérdida promedio de la época 2: 2.3136 y de la época 3: 2.3106. Cierre: 3/3 épocas completadas en **1963.57 s**, con pérdida final de 2.3106.

![Figura 18](../evidencias/04_entrenamiento/03_grafica_perdida.png)

**Figura 18.** Gráfica de pérdida por época (`04_entrenamiento/03_grafica_perdida.png`): 2.3123, 2.3136 y 2.3106. La pérdida casi no varía, por lo que la tarea sirve como carga de cómputo y no como entrenamiento con convergencia.

![Figura 19](../evidencias/04_entrenamiento/04_grafica_cpu_ram.png)

**Figura 19.** Gráficas de uso de CPU y RAM del monitor del notebook (`04_entrenamiento/04_grafica_cpu_ram.png`), con unas 660 muestras. La CPU oscila entre 0 % y 100 % con picos frecuentes; la RAM del sistema sube de cerca de 31.5 % al inicio a una banda de 44 % a 51.5 %.

### 3.5 Recuperación

![Figura 20](../evidencias/05_recuperacion/01_htop.png)

**Figura 20.** htop en recuperación (`05_recuperacion/01_htop.png`): núcleos en 3.3 / 3.3 / 21.2 / 1.3 %, load average 1.02 / 0.89 / 0.83, 69 tareas, memoria 1.56 GB de 3.83 GB y **swap en uso: 300 MB** de 2.00 GB. Uptime de 02:12:14.

![Figura 21](../evidencias/05_recuperacion/02_docker_stats.png)

**Figura 21.** `docker stats` en recuperación (`05_recuperacion/02_docker_stats.png`): `estres_jupyter` 27.39 % CPU y 1.098 GiB (28.70 %); `estres_app` 1.74 % y 75.14 MiB; `estres_postgres` 0.47 % y 41.32 MiB; `estres_pgadmin` 0.06 % y 99.3 MiB. Block I/O acumulado de Jupyter: 1.7 GB leídos y 2.42 GB escritos. La captura no incluye hora.

![Figura 22](../evidencias/05_recuperacion/03_vmstat.png)

**Figura 22.** `vmstat 2 5` en recuperación (`05_recuperacion/03_vmstat.png`): `swpd` en 391 456 KB (≈ 382 MB), memoria libre ≈ 1.33 GB y CPU inactiva entre 69 % y 97 %. La primera fila (promedio) registra `si` 13 y `so` 335; las demás, 0. La última fila marca `wa` 8.

![Figura 23](../evidencias/05_recuperacion/04_dashboard.png)

**Figura 23.** Dashboard en recuperación (`05_recuperacion/04_dashboard.png`): CPU 10.7 %, RAM 45.4 %, load average 0.85, 0 conexiones activas, 0 en lock wait y latencia de **39 ms**. Los contadores corresponden a otra corrida (60 s): HTTP Flood con 86 correctas, 11 errores y 15 273 ms promedio; Query Flood con 2 correctas, 38 errores y 53 648 ms promedio.

![Figura 24](../evidencias/05_recuperacion/05_iostat.png)

**Figura 24.** `iostat -xz 2` en recuperación (`05_recuperacion/05_iostat.png`, 17 dic 2026; texto completo en `registros/recuperacion_iostat.txt`). El primer bloque es el promedio desde el arranque (`%iowait` 2.91). En los 7 intervalos siguientes `%iowait` es 0.00 % y `%idle` va de 40.56 % a 86.12 % (promedio 64.95 %), con `%user` de 4.48 % a 32.58 % y `%system` de 9.40 % a 30.01 %: el sistema se está recuperando, pero no está en reposo. Esta captura sustituye al archivo duplicado de `vmstat` que existía antes con ese nombre.

### 3.6 Mecanismos web por separado (17 dic)

![Figura 25](../evidencias/06_solo_web/01_http.png)

**Figura 25.** HTTP Flood (`06_solo_web/01_http.png`), dos segundos después de iniciar (quedaban 58 s): CPU 29.6 %, RAM 32.3 %, load average 1.71, 0 conexiones activas, latencia de 917 ms. HTTP Flood con 2 respuestas correctas, 0 errores y 1 122 ms promedio hasta ese momento. Las otras tarjetas conservan contadores de corridas anteriores.

![Figura 26](../evidencias/06_solo_web/02_query.png)

**Figura 26.** Query Flood en el panel (`06_solo_web/02_query.png`), con 47 s restantes: CPU **99.2 %**, RAM 37.5 %, load average **18.71**, **20 conexiones activas**, 0 en lock wait y latencia de **3 414 ms**. El HTTP Flood de la corrida anterior terminó con 80 correctas, 11 errores y 16 297 ms promedio.

![Figura 27](../evidencias/06_solo_web/03_query_pg_activity.png)

**Figura 27.** `pg_stat_activity` durante el Query Flood (`06_solo_web/03_query_pg_activity.png`; texto en `registros/query_pg_activity.txt`): 20 sesiones `state = active`, sin `wait_event_type`, con duraciones de 39.18 a 39.86 s, todas con la consulta `SELECT p.category, o.customer_id % 200 AS bucket, count(*) ...`. Las consultas están ejecutándose en CPU, no esperando.

![Figura 28](../evidencias/06_solo_web/04_insert.png)

**Figura 28.** Insert Flood en el panel (`06_solo_web/04_insert.png`), con 48 s restantes: CPU 97.5 %, RAM 33.8 %, load average 3.77, latencia de **10 190 ms**. El Query Flood anterior terminó con 0 correctas, 20 errores y 73 474 ms promedio. Las 0 conexiones activas del panel no coinciden con las 10 sesiones `INSERT` del registro `postgres_query/pg_activity_insert.txt`; el panel se sirve desde el proceso saturado y su lectura no es concluyente.

![Figura 29](../evidencias/06_solo_web/05_insert_iostat.png)

**Figura 29.** `iostat -xz 2` durante el Insert Flood (`06_solo_web/05_insert_iostat.png`; texto en `registros/insert_iostat.txt`). En los 7 intervalos posteriores al promedio acumulado, `%system` va de 40.90 % a 62.39 % (promedio 49.38 %), `%user` de 31.02 % a 50.88 %, `%iowait` de 0.00 % a 0.16 % (promedio 0.02 %) y `%idle` de 0.18 % a 24.08 %. No hay I/O wait apreciable; el tiempo de CPU en el kernel es alto.

`registros/postgres_query/pg_activity_insert.txt` (11 filas): 10 `INSERT INTO stress_events ... unnest` activos, con `Lock/extend` en 5, `IO/DataFileWrite` en 4 y `IO/DataFileExtend` en 1, más una sesión inactiva del propio panel (`Client/ClientRead`). `extend` indica que varias sesiones compiten por ampliar la misma tabla.

![Figura 30](../evidencias/06_solo_web/06_lock.png)

**Figura 30.** Lock Contention en el panel (`06_solo_web/06_lock.png`), con 53 s restantes: CPU 95.6 %, RAM 33.8 %, load average 3.67, **20 conexiones activas, 19 en lock wait** y latencia de 562 ms. El Insert Flood anterior terminó con 21 correctas, 0 errores y 66 018 ms promedio.

![Figura 31](../evidencias/06_solo_web/07_lock_pg.png)

**Figura 31.** `pg_stat_activity` y `pg_locks` durante Lock Contention (`06_solo_web/07_lock_pg.png`; texto en `registros/lock_pg_activity.txt` y `registros/lock_pg_locks.txt`): 19 sesiones con `wait_event_type = Lock` (18 `tuple` y 1 `transactionid`) ejecutando `UPDATE stress_accounts SET balance = balance + 1 WHERE id = ...`, y en `pg_locks` 16 `ShareLock` de tipo `transactionid` con `granted = f`. Una corrida anterior (`registros/postgres_query/pg_locks_query.txt`) muestra 9 `ShareLock` no concedidos.

### 3.7 Medida de gestión (17 dic)

![Figura 32](../evidencias/07_optimizacion/antes_comando_despues.png)

**Figura 32.** Intento de medida de gestión (`07_optimizacion/antes_comando_despues.png`; texto en `registros/optim_*.txt`). `docker stats` antes: `estres_app` **106.94 %** y `estres_postgres` 10.09 %. Comando: `docker update --cpus 0.5 estres_app`. Tras `sleep 15`: `estres_app` **1.24 %** y `estres_postgres` 0.31 %. Después se revirtió con `docker update --cpus 4 estres_app`. **Esta caída no demuestra el efecto del límite:** un tope de 0.5 CPU permitiría hasta unos 50 % y no 1.24 %, y `postgres` también bajó, lo que indica que la carga ya había terminado o disminuido.

Dos ejecuciones previas con `scripts/optimizar.py --medida renice` (`registros/optimizado_20261217_183546/` y `registros/optimizado_20261217_221227/`) se hicieron sin carga (`estres_app` en 0.00 % en los `antes/docker_stats.txt`); la primera cambió la prioridad del PID 1578 de 0 a 10 y la segunda dejó el PID 1687 en 10 (ya tenía prioridad 10). Sus archivos `comparacion.md` no contienen una comparación numérica. Por eso no se reporta una mejora medida.

### 3.8 Corridas finales instrumentadas (17 dic)

Además de las capturas de las Figuras 25–31, se conservaron registros de corridas individuales posteriores con 10 conexiones y duración configurada de 60 s. Estos resultados no deben confundirse con las capturas anteriores del panel:

| Mecanismo | Parámetros | Resultado final | Observación |
|---|---|---|---|
| HTTP Flood | 10 conexiones, 60 s, 10 000 iteraciones | 419 correctas, 0 errores; promedio 1 439 ms | CPU 74.5 %, RAM 30.9 %, load average 2.76; `docker_stats_http.txt` y `metrics_http.txt`. |
| Query Flood | 10 conexiones, 60 s | 1 correcta, 24 errores; promedio 32 547 ms | Se observaron consultas activas y esperas en PostgreSQL; `postgres_query/pg_activity_query.txt`. |
| Insert Flood | 10 conexiones, 60 s, lote 1 000 | 844 correctas, 0 errores; promedio 714 ms | `INSERT` activos y esperas `Lock/extend`; `postgres_query/pg_activity_insert.txt`. |
| Lock Contention | 10 conexiones, 60 s, retención 2 000 ms | 33 correctas, 0 errores; promedio 21 388 ms | 9 solicitudes `ShareLock` no concedidas; `postgres_query/pg_locks_query.txt`. |

Son corridas individuales, no una prueba simultánea con el notebook.

## 4. Análisis por herramienta

**htop.** En reposo el load average es 0.38 y los núcleos están entre 2 % y 5 %. Durante el estrés los cuatro núcleos quedan entre 95.1 % y 98.1 % y el load average sube a 7.60, cerca del doble de los 4 núcleos lógicos, lo que indica una cola de procesos que espera CPU. En recuperación el load average baja a 1.02, aunque el swap permanece en uso (300 MB). La vista de árbol capturada no deja ver el proceso Python causante; este se identificó con docker stats.

**docker stats.** El contenedor `estres_jupyter` pasa de 0.01 % a 118.27 % de CPU (más de un núcleo completo) y de 142.9 MiB a 2.28 GiB de RAM (59.58 % del límite de 3.827 GiB), por lo que es el principal consumidor. En esa captura `estres_app` y `estres_postgres` están en 0.00 %. En recuperación Jupyter sigue en 27.39 % de CPU y 1.098 GiB, es decir, no volvió al estado de reposo.

**vmstat.** Con `vmstat_estres.txt` (60 muestras, una cada 2 s; 59 útiles al excluir la primera fila, que es el promedio desde el arranque): la cola de ejecución `r` promedia 29.4 y llega a 51; `us` promedia 48.9 % y `sy` 44.5 %; `id` promedia 6.2 %. La memoria libre cae de 686 MB a unos 58 MB en las primeras 15 muestras (≈ 30 s) y el swap empieza a usarse hacia la muestra 18 (`swpd` de 36 KB a 6 876 KB; `so` > 0 en 13 de 59 muestras, máximo 1 292). `si` permanece en 0 y `wa` promedia 0.4 % (máximo 5 %).

**iostat.** En reposo `%iowait` es 0.00 % y `%idle` supera 84 %. En estrés combinado, los intervalos posteriores al promedio acumulado muestran `%iowait` de 0.00–0.13 % y `%idle` de 0.13 % a 64.68 %. Durante el Insert Flood aislado, `%iowait` promedió 0.02 % (máx. 0.16 %) y `%system` 49.38 %; en recuperación, `%iowait` fue 0.00 % y `%idle` promedió 64.95 %. El disco no fue el factor limitante en ninguna prueba medida. En WSL 2, `iostat` dentro de la distribución puede no reflejar toda la actividad del disco virtual del anfitrión.

**Dashboard.** En la tanda del 14 de diciembre la latencia pasó de 17 ms (reposo) a 365 ms (estrés combinado) y volvió a 39 ms (recuperación). En los mecanismos aislados del 17 de diciembre alcanzó 917 ms (HTTP, a los 2 s), 3 414 ms (Query), 10 190 ms (Insert) y 562 ms (Lock). El panel se sirve desde el mismo proceso de Node.js que genera la carga web, por lo que sus lecturas durante la saturación (por ejemplo, 0 conexiones activas durante el Insert Flood) no son concluyentes frente a `pg_stat_activity`.

**pg_stat_activity y pg_locks.** Query Flood: 20 sesiones `active` de unos 39 s sin evento de espera (Figura 27). Insert Flood: 10 `INSERT` activos con `Lock/extend` (5), `IO/DataFileWrite` (4) y `IO/DataFileExtend` (1). Lock Contention: 19 sesiones en `Lock` (18 `tuple`, 1 `transactionid`) y 16 `ShareLock` no concedidos (Figura 31). El reposo del 17 de diciembre (`reposo_20261217_222531/pg_stat_activity_locks.txt`) muestra 0 sesiones activas y solo 2 bloqueos concedidos de la propia consulta. No hay `pg_stat_activity` de la ejecución combinada con el notebook.

**Query Flood.** En las corridas iniciales del 14 y 17 de diciembre el contador terminó con 0 correctas (40 errores y 20 errores, respectivamente, en los registros descritos), aunque en PostgreSQL se observaron 20 consultas activas. En la corrida individual instrumentada del 17 de diciembre, el resultado final fue distinto: 1 correcta y 24 errores, con promedio de 32 547 ms. Las cifras corresponden a ejecuciones diferentes y no deben mezclarse. **Causa más coherente con las mediciones:** el equipo (4 núcleos y 3.83 GiB de RAM compartidos entre cuatro contenedores y WSL 2) no alcanza a terminar 20 consultas pesadas simultáneas dentro de los 60 s; el cuello de botella fue la CPU (99.2 %, load average 18.71) y no la RAM (37.5 % en el panel), aunque la poca memoria limita la caché de PostgreSQL. Las consultas que siguen en curso al terminar el temporizador se cuentan como errores. No se confirmó con `docker logs estres_app`.

**Corridas finales instrumentadas.** En una tanda individual posterior con 10 conexiones por mecanismo, HTTP Flood terminó con 419 respuestas correctas y 0 errores (1 439 ms promedio); Query Flood con 1 correcta y 24 errores (32 547 ms); Insert Flood con 844 correctas y 0 errores (714 ms); y Lock Contention con 33 correctas y 0 errores (21 388 ms). Los registros de PostgreSQL confirman actividad durante Query, Insert y Lock. Son resultados de corridas separadas, no una prueba combinada con el notebook.

**Reposo del 17 de diciembre.** `vmstat` (18 muestras de 2 s, excluyendo la primera): `r` máx. 15, `us` promedio 14.5 %, `sy` 17.7 %, `id` 64.8 %, `wa` promedio 3.2 % (máx. 37 %), `swpd` constante en 748 KB y `si` = `so` = 0. Latencia de `/api/metrics`: 51.6 ms promedio (14.0–201.8 ms, 18 muestras). `docker stats` (7 muestras): `estres_postgres` promedio 10.44 % (máx. 31.76 %), `estres_jupyter` 9.19 % (máx. 63.97 %) y `estres_app` 4.99 %. Este reposo no es limpio porque las propias herramientas de monitoreo generaban actividad; debe usarse con esa advertencia.

## 5. Archivos TXT

Todos los registros están en `evidencias/registros/`:

| Archivo o carpeta | Contenido | Escenario |
|---|---|---|
| `vmstat_estres.txt` | 60 muestras de `vmstat 2 60` (≈ 2 min), sin modificar | Estrés combinado, 14 dic |
| `docker_stats_http.txt`, `metrics_http.txt` | `docker stats --no-stream` y `/api/metrics` (CPU 74.5 %, RAM 30.9 %, load 2.76) | HTTP Flood, 17 dic |
| `query_pg_activity.txt` | 20 sesiones `active` de unos 39 s | Query Flood, 17 dic |
| `postgres_query/pg_activity_query.txt` | 4 consultas activas; se observaron esperas IPC MessageQueueSend e IO/BufFileRead | Query Flood, corrida individual final, 17 dic |
| `postgres_query/pg_activity_insert.txt` | 11 filas; 10 `INSERT` con `Lock/extend` y `IO` | Insert Flood, 17 dic |
| `insert_iostat.txt` | `iostat -xz` (8 bloques; el primero es el promedio acumulado) | Insert Flood, 17 dic |
| `lock_pg_activity.txt`, `lock_pg_locks.txt` | 19 sesiones en `Lock`; resumen de `pg_locks` | Lock Contention, 17 dic |
| `postgres_query/pg_locks_query.txt` | 9 `ShareLock` no concedidos de una corrida anterior | Lock Contention, 17 dic |
| `reposo_20261217_222531/` | `vmstat`, `iostat`, `docker_stats`, `latencia`, `pg_stat_activity_locks`, `hora_inicio` y `uptime_inicio` (22:25:31, uptime 1 h 15 min) | Reposo, 17 dic |
| `docker_stats_recuperacion.txt`, `metrics_recuperacion.txt` | `docker stats` y `/api/metrics` (CPU 8.7 %, RAM 30.3 %, load 1.52) | Recuperación, 17 dic |
| `recuperacion_iostat.txt` | `iostat -xz` (8 bloques) | Recuperación, 17 dic |
| `optim_antes_docker_stats.txt`, `optim_accion.txt`, `optim_despues_docker_stats.txt` | `docker stats` antes y después de `docker update --cpus 0.5 estres_app` | Medida de gestión, 17 dic |
| `optimizado_20261217_183546/`, `optimizado_20261217_221227/` | `antes/` y `despues/` (`docker_stats`, `docker_ps`, `vmstat`), `accion.txt`, `comparacion.md` | `renice`, sin carga, 17 dic |

El primer bloque de `iostat` y la primera fila de `vmstat` de cada archivo son promedios desde el arranque. Existen registros de las corridas web individuales y de actividad de PostgreSQL; no existen registros sincronizados completos de la ejecución combinada con el notebook ni una corrida aislada del notebook acompañada por todas las métricas del sistema.

## 6. Tabla comparativa de resultados

| Estado | CPU (%) | RAM (%) | Load average (1/5/15) | Swap | I/O wait | Conexiones activas | Evidencia |
|---|---:|---:|---|---|---:|---:|---|
| Reposo | 3.8 (htop, promedio de núcleos); 1.7 (dashboard) | 20.3 (777 MB / 3.83 GB); 27.3 (dashboard) | 0.38 / 0.54 / 0.64 | 0 K usado; `si` = `so` = 0 | 0.00 % (iostat); `wa` 0 (vmstat) | 0 (dashboard) | Figuras 3, 7, 8, 9, 10 |
| Estrés | 96.5 (htop, promedio de núcleos); 99.3 (dashboard); `estres_jupyter` 118.27 % | 42.0 (1.61 GB / 3.83 GB); 93.2 (dashboard); `estres_jupyter` 59.58 % | 7.60 / 3.15 / 2.48; 9.46 (dashboard) | `swpd` hasta 6 876 KB; `so` máx. 1 292 (13 de 59 muestras útiles); `si` 0 | `wa` promedio 0.4, máx. 5 (vmstat); 0.00–0.13 (iostat, intervalos) | 0 (dashboard); `pg_stat_activity` n/d | Figuras 11–15 y `vmstat_estres.txt` |
| Recuperación (14 dic) | 7.3 (htop, promedio de núcleos); 10.7 (dashboard) | 40.7 (1.56 GB / 3.83 GB); 45.4 (dashboard) | 1.02 / 0.89 / 0.83; 0.85 (dashboard) | 300 MB usados (htop); `swpd` 391 456 KB (vmstat) | `wa` 3, 0, 0, 0, 8 (vmstat) | 0 (dashboard) | Figuras 20–23 |
| Reposo (17 dic) | 35.2 (100 − `id` promedio, vmstat) | n/d | 0.96 / 1.08 / 1.35 (`uptime`) | `swpd` 748 KB; `si` = `so` = 0 | `wa` 3.2 promedio, 37 máx. (vmstat) | 0 (`pg_stat_activity`) | `reposo_20261217_222531/` |
| Solo HTTP Flood (17 dic) | 29.6 (dashboard); `estres_app` 106.94 % (docker stats) | 32.3 (dashboard) | 1.71 (dashboard) | n/d | n/d | 0 (dashboard) | Figura 25; `optim_antes_docker_stats.txt` |
| Solo Query Flood (17 dic) | 99.2 (dashboard) | 37.5 (dashboard) | 18.71 (dashboard) | n/d | n/d | 20 (dashboard); 20 `active` (`pg_stat_activity`) | Figuras 26 y 27 |
| Solo Insert Flood (17 dic) | 97.5 (dashboard); `%system` 49.38 (iostat) | 33.8 (dashboard) | 3.77 (dashboard) | n/d | 0.02 promedio, 0.16 máx. (iostat) | 10 `INSERT` activos (`pg_stat_activity`) | Figuras 28 y 29 |
| Solo Lock Contention (17 dic) | 95.6 (dashboard) | 33.8 (dashboard) | 3.67 (dashboard) | n/d | n/d | 20 (dashboard); 19 en `Lock` | Figuras 30 y 31 |
| Optimizado (17 dic) | `estres_app` 106.94 → 1.24 (docker stats); no atribuible al límite | n/d | n/d | n/d | n/d | n/d | Figura 32 |
| Recuperación (17 dic) | 8.7 (dashboard); `%idle` 40.56–86.12 (iostat) | 30.3 (dashboard) | 1.52 (dashboard) | n/d | 0.00 (iostat, 7 intervalos) | 0 (dashboard) | Figura 24; `metrics_recuperacion.txt` |
| HTTP Flood final (17 dic) | 74.5 (API metrics) | 30.9 (API metrics) | 2.76 (API metrics) | n/d | n/d | n/d | `metrics_http.txt`; 419 ok, 0 errores |
| Query Flood final (17 dic) | n/d | n/d | n/d | n/d | n/d | Consultas activas observadas en PostgreSQL | `postgres_query/pg_activity_query.txt`; 1 ok, 24 errores |
| Insert Flood final (17 dic) | n/d | n/d | n/d | n/d | n/d | INSERT activos y esperas Lock/extend | `postgres_query/pg_activity_insert.txt`; 844 ok, 0 errores |
| Lock Contention final (17 dic) | n/d | n/d | n/d | n/d | n/d | 9 ShareLock no concedidos | `postgres_query/pg_locks_query.txt`; 33 ok, 0 errores |

Los porcentajes de RAM de htop y del dashboard difieren porque el kernel y la aplicación calculan la memoria usada de forma distinta; en cada celda se indica la fuente. Las filas del 17 de diciembre provienen de capturas sin hora visible y, en cada mecanismo, el panel y PostgreSQL se consultaron en momentos distintos de la corrida.

## 7. Conclusión de monitoreo

**Recurso con mayor presión.** La CPU. En el estrés los cuatro núcleos quedaron entre 95 % y 98 %, el load average llegó a 7.60 sobre 4 núcleos y `vmstat` registró hasta 51 procesos en cola con la CPU inactiva en 0 % en la mayoría de las muestras. Detrás de ella, la memoria: la RAM libre se redujo a unos 58 MB, se activó el swap (`so` hasta 1 292) y `estres_jupyter` llegó a 2.28 GiB (59.58 % del total). El disco no limitó el rendimiento: el I/O wait promedió 0.4 % en `vmstat` y `iostat` mostró 0.00–0.13 % en los intervalos medidos.

**Proceso o contenedor relacionado.** En el estrés combinado, `estres_jupyter` (entrenamiento PyTorch), con 118.27 % de CPU, identificado con `docker stats`. En los mecanismos aislados: `estres_app` (106.94 % de CPU) con el HTTP Flood; los procesos `postgres` con el Query Flood (20 consultas activas, load average 18.71), el Insert Flood (esperas `Lock/extend` y `%system` de 49.38 %) y Lock Contention (19 sesiones en espera de bloqueo y 16 `ShareLock` no concedidos). La carga web se refleja en la latencia del dashboard (17 ms en reposo; 365 ms en estrés combinado; hasta 10 190 ms con el Insert Flood).

**Recuperación.** Tras detener las cargas (14 dic), el load average bajó a 1.02, la CPU a 7.3 % y la latencia a 39 ms. Sin embargo, el sistema no volvió exactamente a la línea base: el swap seguía ocupado (300 MB en htop, ≈ 382 MB en `vmstat`) y `estres_jupyter` mantenía 27.39 % de CPU y 1.098 GiB de RAM. En la tanda del 17 de diciembre, `iostat` registró `%iowait` 0.00 % y `%idle` promedio de 64.95 %.

**Limitaciones de las capturas y registros.**

- La captura de docker stats del estrés combinado (14 dic) muestra a `estres_app` y `estres_postgres` en 0.00 %; no hay una captura con ambas cargas activas a la vez ni `pg_stat_activity` durante la ejecución combinada.
- Las capturas del 14 de diciembre provienen de sesiones distintas (uptime de 15 min, 38 min y 2 h 12 min; docker stats con horas 10:11 y 14:53), y la configuración de swap cambió entre sesiones (1.0 y 2.00 GiB). El reposo del 17 de diciembre no es limpio por la actividad de las propias herramientas.
- Las capturas del panel del 17 de diciembre no tienen hora, y los contadores de cada tarjeta pueden provenir de corridas distintas.
- No hay una corrida aislada del notebook con monitoreo del sistema.
- No hay una medida de gestión con efecto atribuible (Figura 32): las dos ejecuciones de `renice` se hicieron sin carga y la reducción de `estres_app` de 106.94 % a 1.24 % no puede atribuirse al límite de 0.5 CPU.
- En las corridas iniciales, Query Flood terminó con 0 correctas; en la corrida individual instrumentada finalizó con 1 correcta y 24 errores. La causa probable de los tiempos elevados es la saturación de CPU y la capacidad limitada del equipo, pero no se confirmó con `docker logs estres_app`.
- En WSL 2, `iostat` puede subestimar la actividad del disco del anfitrión.
- El primer bloque de `iostat` y la primera fila de `vmstat` son promedios desde el arranque y no deben leerse como una muestra puntual.
- La CPU del notebook proviene de `psutil.cpu_percent()`, una muestra puntual sin intervalo fijo, por lo que se ve irregular (0 % a 100 %).
- Versiones de Docker y Compose y la distribución Linux no son visibles en las capturas.
- La RAM de WSL (3.83 GiB) está por debajo de los 8 GB recomendados en el enunciado.

## 7.1 Estado de cierre

No quedan capturas adicionales planificadas para esta versión. La ejecución simultánea completa no se repite debido al bloqueo severo ocurrido durante el intento y a la ausencia de registros sincronizados verificables. La salida del notebook y las pruebas web individuales se conservan y se describen por separado. Estas limitaciones son parte del alcance declarado, no tareas pendientes.

## 8. Anexos

- `vmstat_estres.txt` (original, sin modificar): 60 muestras de `vmstat 2 60` durante el estrés combinado.
- Los demás registros de texto de `evidencias/registros/` (inventario en la sección 5), generados el 17 de diciembre de 2026.

