# Guía de ejecución del laboratorio

Esta guía acompaña el `docker-compose.yml` y el notebook publicados en la raíz del repositorio. Realice las pruebas únicamente en el equipo local de laboratorio.

## 1. Preparación

Desde la raíz del repositorio:

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Verifique que los cuatro servicios estén activos. Si alguno falla:

```bash
docker compose logs --tail=100
```

Abra el dashboard en [http://localhost:3001](http://localhost:3001), pulse **Preparar base de datos** y espere el mensaje de confirmación. Abra JupyterLab en [http://localhost:8888](http://localhost:8888) e ingrese el token definido localmente en `.env`.

## 2. Línea base (reposo)

Antes de activar cargas, registre el estado inicial:

```bash
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
free -h
nproc
df -h /
htop
docker stats --no-stream
vmstat 2 10
iostat -xz 2 10
```

Tome las capturas de reposo y anote fecha, hora y condiciones del equipo.

## 3. Actividad 1: aplicación web

En el dashboard, pruebe los mecanismos individualmente y con parámetros moderados. Para cada uno, registre el mecanismo, conexiones, duración, respuestas correctas/errores, latencia observada y métricas del sistema.

| Mecanismo | Comportamiento que se analiza |
|---|---|
| HTTP Flood | Peticiones al endpoint de ping con trabajo de hashing síncrono en Node.js |
| Query Flood | Consultas con JOIN, agregación y percentil sobre los datos semilla |
| Insert Flood | Inserciones por lotes en la tabla de eventos |
| Lock Contention | Transacciones concurrentes que actualizan una fila compartida |

No es necesario ejecutar todos los mecanismos al máximo. El objetivo es observar y explicar su efecto, no bloquear el equipo.

## 4. Actividad 2: entrenamiento IA

En JupyterLab, abra `training_ai_model.ipynb` desde `work`. Ejecute las celdas en orden y registre la configuración efectiva: `IMG_SIZE`, `BATCH_SIZE`, `num_workers`, épocas y tiempo de ejecución. El archivo del repositorio utiliza actualmente resolución 750, batch 1 y cero workers.

Antes de repetir el entrenamiento, compruebe la memoria disponible. Si el equipo se vuelve inestable, interrumpa el kernel y espere a que se estabilice.

## 5. Escenario simultáneo

1. Inicie los mecanismos de la aplicación que se hayan seleccionado para la prueba.
2. Inicie el entrenamiento del notebook.
3. Confirme que ambas cargas permanezcan activas al mismo tiempo.
4. Observe `htop`, `docker stats`, `vmstat`, `iostat` y, cuando sea posible, `pg_stat_activity`.
5. Registre valores con hora y capture el estado simultáneo.
6. Aplique una medida de gestión que esté contemplada por la guía del curso y sea segura para el equipo. Anote el cambio exacto y mida nuevamente.

No describa una optimización como exitosa si no existe una medición comparable anterior y posterior.

## 6. Recuperación

1. Use **Detener todo** en el dashboard.
2. Interrumpa el kernel del notebook desde JupyterLab.
3. Espere a que terminen las operaciones pendientes.
4. Vuelva a consultar `htop`, `docker stats`, `vmstat` e `iostat`.
5. Guarde las capturas de recuperación y anote cuánto tardó el sistema en estabilizarse.

## 7. Guardar registros de texto

Los siguientes comandos generan registros nuevos en el momento de su ejecución:

```bash
mkdir -p evidencias/registros
vmstat 2 60 > evidencias/registros/vmstat_escenario.txt
iostat -xz 2 10 > evidencias/registros/iostat_escenario.txt
docker stats --no-stream > evidencias/registros/docker_stats_escenario.txt
```

Para obtener un registro de Docker durante una prueba, ejecute `docker stats` en una terminal y guarde su salida. Los registros actuales no reconstruyen datos históricos de capturas anteriores.

## 8. Cierre

```bash
docker compose down
```

No use `docker compose down -v` salvo que quiera eliminar deliberadamente los volúmenes persistentes y todos los datos de prueba.

## Hoja mínima de registro

Valores tomados de las capturas de `evidencias/` y de `vmstat_estres.txt` (equipo: WSL 2, 4 núcleos lógicos, 3.83 GiB de RAM, 2 GiB de swap; pruebas del 14 de diciembre de 2026). Donde aparece **PENDIENTE** no existe evidencia en el repositorio y debe medirse; `n/d` indica que la captura no muestra ese dato.

| Escenario | Hora | CPU (%) | RAM (%) | Swap in/out | Load average (1/5/15 min) | I/O wait | Conexiones activas | Latencia (ms) | Observaciones |
|---|---|---:|---:|---|---|---:|---:|---:|---|
| Reposo | 10:11 (docker stats) | 3.8 (htop, promedio de 4 núcleos: 5.2/2.0/4.0/4.0) | 20.3 (777 MB / 3.83 GB) | 0 / 0 | 0.38 / 0.54 / 0.64 | 0.00 (iostat) | n/d | n/d | 59 tareas, 175 hilos. `estres_jupyter` 0.01 % CPU y 142.9 MiB; `estres_app` 56.3 MiB; `estres_postgres` 36.4 MiB. |
| Web | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | No hay capturas de htop/vmstat/iostat con solo la aplicación activa. Insert Flood y Lock Contention figuran con 0 ejecuciones en el dashboard. |
| Notebook | PENDIENTE | 0–78.1 (psutil por batch) | 43.1–50.3 (psutil, sistema) | PENDIENTE | PENDIENTE | PENDIENTE | n/d | n/d | Del log de entrenamiento: proceso Python 1.012–1.093 GB de RAM, 3 épocas de 200 batches, loss promedio época 1 = 2.3123. Verificar que esta corrida fue sin carga web. |
| Simultáneo | 14:53 (docker stats) | 96.5 (htop, núcleos 98.1/96.3/96.4/95.1); 99.3 (dashboard) | 42.0 (htop, 1.61 GB / 3.83 GB); 93.2 (dashboard) | `so` máx. 1292, `si` 0; `so` > 0 en 13 de 60 muestras; `swpd` hasta 6876 KB | 7.60 / 3.15 / 2.48 (htop); 9.46 (dashboard) | 0–7 % (vmstat, promedio 0.5) | 0 (dashboard); `pg_stat_activity` PENDIENTE | 365 (dashboard) | `estres_jupyter` 118.27 % CPU y 2.28 GiB (59.58 %). Cola de ejecución `r` hasta 51 (promedio 28.9). `us` 48.2 % y `sy` 43.8 % en promedio; `id` 7.4 %. HTTP Flood: 153 ok, 32 errores, 36117 ms promedio. Query Flood: 0 ok, 40 errores, 175387 ms promedio. |
| Optimizado | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | PENDIENTE | No hay evidencia de `renice`, `docker update` u otra medida aplicada con medición antes/después. |
| Recuperación | n/d | 7.3 (htop: 3.3/3.3/21.2/1.3); 10.7 (dashboard) | 40.7 (htop, 1.56 GB / 3.83 GB); 45.4 (dashboard) | vmstat: primera línea `si` 13 / `so` 335 (promedio desde el arranque), luego 0 / 0; htop muestra 300 MB de swap en uso | 1.02 / 0.89 / 0.83 (htop); 0.85 (dashboard) | 0 (vmstat, salvo la primera línea) | 0 (dashboard) | 39 (dashboard) | `estres_jupyter` 27.39 % CPU y 1.098 GiB; `estres_postgres` 0.47 %. La latencia volvió de 365 a 39 ms. |

### Notas para interpretar la tabla

- **Cuello de botella:** CPU. En el escenario simultáneo `us + sy` queda cerca del 92 % en promedio, el load average (7.60) es casi el doble de los 4 núcleos y el I/O wait es bajo; el disco no fue el factor limitante.
- **Dos medidas de RAM:** htop calcula memoria usada por el kernel, mientras que el dashboard usa `os.freemem()` dentro del contenedor, por lo que sus porcentajes difieren. Indique siempre la fuente.
- **Swap:** `swpd` en `vmstat_estres.txt` llegó a unos 6.7 MB, mientras que htop en recuperación marca 300 MB. Corresponden a momentos distintos de la sesión (uptime de 38 min frente a 2 h 12 min); aclárelo en el informe.
- **Query Flood sin respuestas correctas:** las 40 consultas fallaron con la CPU saturada; el código fija `statement_timeout` de 120 s, causa probable de los errores. Conviene confirmarlo con `docker logs estres_app`.
- **Registros que faltan para completar la hoja:** corrida solo web, corrida solo notebook, `pg_stat_activity` / `pg_locks` durante el estrés, y una medida de optimización con mediciones antes y después.
