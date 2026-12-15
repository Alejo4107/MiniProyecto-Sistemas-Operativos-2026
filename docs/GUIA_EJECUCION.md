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

| Escenario | Hora | CPU (%) | RAM (%) | Swap in/out | Load average | I/O wait | Conexiones activas | Latencia (ms) | Observaciones |
|---|---|---:|---:|---|---:|---:|---:|---:|---|
| Reposo | Por completar | — | — | — | — | — | — | — | |
| Web | Por completar | — | — | — | — | — | — | — | |
| Notebook | Por completar | — | — | — | — | — | — | — | |
| Simultáneo | Por completar | — | — | — | — | — | — | — | |
| Optimizado | Por completar | — | — | — | — | — | — | — | |
| Recuperación | Por completar | — | — | — | — | — | — | — | |

Complete la tabla con mediciones propias. No use guiones como resultados finales; son campos pendientes de diligenciar.
