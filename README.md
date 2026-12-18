# Servidor de Aplicaciones Bajo Estrés

**Mini-proyecto de Sistemas Operativos · Universidad del Valle · Sede Tuluá · 2026**

Este repositorio contiene un laboratorio reproducible para observar cómo compiten por los recursos de un sistema operativo dos cargas de trabajo: una aplicación web que genera actividad sobre Next.js y PostgreSQL, y un notebook de entrenamiento de una red neuronal con PyTorch.

> **Uso académico y local:** los mecanismos generan carga intencional. Ejecute el laboratorio únicamente en una máquina de pruebas bajo su control. No exponga los puertos del laboratorio a Internet ni reutilice estas credenciales en otros servicios.

## Integrantes

| Nombre | Código |
|---|---|
| Jose Emanuel Cuervo Buitrago | 2559905 |
| Jhon David Ceballos Yate | 2559724 |
| Alejandro Marin Paez | 2559890 |

Universidad del Valle, Sede Tuluá · Ingeniería de Sistemas · Sistemas Operativos 2026-2 · Docente: Julian Enrique Castro Segura.

## Video de ejecución

🎥 **[Ver el video en YouTube](https://youtu.be/cM2uzWRElpU?si=Oi0FQ9Ieew2FLONv)**

Presentación de los integrantes, estado de reposo, mecanismos de estrés, entrenamiento del notebook y recuperación. La ejecución simultánea se intentó, pero no se conserva evidencia sincronizada completa debido a un crasheo severo del equipo; véase [el cierre final](docs/CIERRE_FINAL.md).

## Contenido

- [Arquitectura](#arquitectura)
- [Requisitos](#requisitos)
- [Puesta en marcha](#puesta-en-marcha)
- [Uso del laboratorio](#uso-del-laboratorio)
- [Mecanismos de estrés](#mecanismos-de-estrés)
- [Monitoreo](#monitoreo)
- [Captura automatizada de evidencias](#captura-automatizada-de-evidencias)
- [Ejecución simultánea y recuperación](#ejecución-simultánea-y-recuperación)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Entregables y documentación](#entregables-y-documentación)
- [Alcance de las mediciones](#alcance-de-las-mediciones)
- [Solución de problemas](#solución-de-problemas)
- [Alcance y seguridad](#alcance-y-seguridad)

## Arquitectura

El entorno se compone de cuatro servicios definidos en `docker-compose.yml`, conectados mediante la red Docker `red_estres`.

| Servicio | Contenedor | Tecnología | Acceso desde el anfitrión |
|---|---|---|---|
| Aplicación de estrés | `estres_app` | Next.js 14, TypeScript y driver `pg` | [http://localhost:3001](http://localhost:3001) |
| Base de datos | `estres_postgres` | PostgreSQL 16 | `localhost:5433` |
| Administración de BD | `estres_pgadmin` | pgAdmin 4 | [http://localhost:5050](http://localhost:5050) |
| Entrenamiento | `estres_jupyter` | JupyterLab (PyTorch CPU y matplotlib se instalan desde las celdas 3 y 5 del notebook) | [http://localhost:8888](http://localhost:8888) |

PostgreSQL conserva sus datos mediante el volumen `pg_data`; pgAdmin utiliza `pgadmin_data`. El notebook se monta desde `./notebooks` en `/home/jovyan/work` dentro del contenedor.

## Requisitos

- Linux o Windows con WSL 2.
- Docker Engine y Docker Compose v2.
- Conexión a Internet durante la primera descarga de imágenes y dependencias.
- Memoria suficiente para el entrenamiento. El notebook del repositorio está ajustado a una resolución de imagen de 750 píxeles y `BATCH_SIZE=1`; aun así, cierre aplicaciones que no sean necesarias.
- Puertos locales disponibles: 3001, 5433, 5050 y 8888.

## Puesta en marcha

1. Clonar el repositorio y entrar en su carpeta:

   ```bash
   git clone https://github.com/Alejo4107/MiniProyecto-Sistemas-Operativos-2026.git
   cd MiniProyecto-Sistemas-Operativos-2026
   ```

2. Crear el archivo de configuración local:

   ```bash
   cp .env.example .env
   ```

   Revise las variables de `.env` antes de iniciar. El archivo `.env` no se publica; `.env.example` contiene valores de laboratorio para facilitar una primera ejecución local. Cámbielos si el entorno lo requiere.

3. Construir e iniciar los servicios:

   ```bash
   docker compose up -d --build
   ```

4. Verificar el estado de los contenedores:

   ```bash
   docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
   docker compose logs --tail=50
   ```

5. Abrir [http://localhost:3001](http://localhost:3001) y pulsar **Preparar base de datos** una sola vez. La operación crea las tablas de prueba y carga datos semilla (5.000 productos y 500.000 órdenes).

6. Consultar el token de Jupyter en el archivo local `.env` y abrir [http://localhost:8888](http://localhost:8888). El notebook está disponible en la carpeta `work`.

Para detener los servicios:

```bash
docker compose down
```

Para detenerlos y eliminar también los volúmenes con los datos persistentes (acción destructiva):

```bash
docker compose down -v
```

## Uso del laboratorio

El dashboard presenta métricas generales y una tarjeta para cada mecanismo. Cada tarjeta permite configurar conexiones y duración, además de un parámetro específico cuando aplica. Use **Iniciar** y **Detener** para controlar cada mecanismo; **Detener todo** detiene los mecanismos de la aplicación.

Antes de iniciar una prueba, prepare la base de datos y confirme que los servicios estén saludables. Comience con parámetros moderados y aumente la carga únicamente dentro del entorno de laboratorio.

## Mecanismos de estrés

| Mecanismo | Implementación | Recurso/efecto que se estudia | Evidencia de observación |
|---|---|---|---|
| HTTP Flood | Peticiones concurrentes a `/api/ping`, cuyo handler realiza hashing SHA-256 síncrono | CPU y event loop de Node.js | `htop`, `docker stats`, latencia del dashboard |
| Query Flood | Consultas `SELECT` con JOIN, agregación y percentil sobre los datos de prueba | CPU de PostgreSQL y consultas activas | `htop`, `pg_stat_activity` |
| Insert Flood | Inserciones por lotes en `stress_events` | Escritura del WAL y actividad de disco | `iostat`, `docker stats` |
| Lock Contention | Transacciones que actualizan una fila compartida y mantienen la transacción abierta brevemente | Espera por bloqueos de fila | `pg_stat_activity`, `pg_locks` |

Cada mecanismo se ejecuta mediante tareas asíncronas dentro del proceso Next.js. Las tareas conservan su propio estado y pool de conexiones para PostgreSQL; el panel incluye además el diagnóstico `/api/diagnostics` con estados de `pg_stat_activity`, consultas largas y locks no concedidos.

Los parámetros tienen límites en el código para evitar valores fuera del rango previsto. El número máximo de conexiones configurables por mecanismo es 90; esto debe considerarse junto con el límite de conexiones de PostgreSQL.

## Monitoreo

Ejecute las herramientas desde una terminal del sistema anfitrión. Se recomienda conservar la salida de texto cuando se requiera como evidencia adicional.

| Herramienta | Comando de referencia | Qué permite observar |
|---|---|---|
| htop | `htop` | Procesos, CPU, RAM, swap y load average |
| vmstat | `vmstat 2 60` | Memoria, swap, procesos, I/O y CPU cada 2 segundos |
| iostat | `iostat -xz 2 10` | Actividad y utilización de dispositivos de almacenamiento |
| Docker stats | `docker stats` | CPU, memoria, red y Block I/O por contenedor |
| PostgreSQL | Consultas de diagnóstico indicadas abajo | Sesiones activas y esperas por bloqueos |

Para guardar registros de texto de una ejecución:

```bash
mkdir -p evidencias/registros
vmstat 2 60 > evidencias/registros/vmstat_estres.txt
iostat -xz 2 10 > evidencias/registros/iostat_estres.txt
docker stats --no-stream > evidencias/registros/docker_stats_estres.txt
```

Estos comandos generan mediciones nuevas en el momento en que se ejecutan; no reconstruyen datos históricos de una prueba anterior. No sustituya resultados reales por valores estimados.

Consultas útiles desde pgAdmin o `psql`:

```sql
-- Conexiones agrupadas por estado
SELECT state, count(*)
FROM pg_stat_activity
WHERE datname = current_database()
GROUP BY state;

-- Consultas activas y duración
SELECT pid, now() - query_start AS duration, state,
       left(query, 100) AS query
FROM pg_stat_activity
WHERE datname = current_database()
  AND state <> 'idle'
ORDER BY duration DESC;

-- Bloqueos no concedidos
SELECT pid, relation::regclass, mode, granted
FROM pg_locks
WHERE NOT granted;
```

## Captura automatizada de evidencias

Los scripts de `scripts/` (Python 3, solo biblioteca estándar) guardan la salida real de `vmstat`, `iostat`, `docker stats`, `pg_stat_activity`/`pg_locks` y la latencia del dashboard en `evidencias/registros/<escenario>_<fecha>/`:

```bash
python3 scripts/capturar_escenario.py simultaneo --duracion 300
python3 scripts/optimizar.py --medida cpus --ventana 60
python3 scripts/resumen_metricas.py evidencias/registros/simultaneo_*
python3 scripts/construir_informes.py    # genera los Word y PDF de E4 y E5 desde docs/ (python-docx y LibreOffice)
```

## Ejecución y recuperación

La guía de ejecución se encuentra en [docs/GUIA_EJECUCION.md](docs/GUIA_EJECUCION.md). Se documentaron el estado de reposo, los mecanismos web por separado, el entrenamiento del notebook y la recuperación. La ejecución simultánea se intentó durante el desarrollo, pero un crasheo severo del equipo impidió conservar una captura sincronizada completa; se decidió no repetirla. Esta limitación se declara en [docs/CIERRE_FINAL.md](docs/CIERRE_FINAL.md) y en los informes.

La optimización que se documente debe corresponder a una acción realmente aplicada y observada. El notebook actual utiliza `IMG_SIZE=750`, `BATCH_SIZE=1` y `num_workers=0`; estos son ajustes de configuración presentes en el archivo, no una medición de mejora por sí solos.

## Estructura del repositorio

```text
.
├── evidencias/                  # Capturas ordenadas por fase (ver docs/CAPTURAS_PENDIENTES.md)
│   ├── 01_entorno/
│   ├── 02_reposo/
│   ├── 03_estres/
│   ├── 04_entrenamiento/
│   ├── 05_recuperacion/
│   ├── 06_solo_web/
│   ├── 07_optimizacion/
│   └── registros/               # Salidas de texto (vmstat, iostat, docker stats...)
├── notebooks/
│   └── training_ai_model.ipynb  # Notebook de entrenamiento
├── stress-app/
│   ├── app/                     # Dashboard y rutas API
│   └── lib/engine.ts            # Lógica de los mecanismos de estrés
├── scripts/                     # Captura y análisis de evidencias (Python)
│   ├── capturar_escenario.py
│   ├── optimizar.py
│   ├── resumen_metricas.py
│   ├── captura_paralela.sh
│   ├── construir_informes.py
│   └── construir_pdfs.py
├── docs/
│   ├── GUIA_EJECUCION.md
│   ├── GUION_VIDEO.md
│   ├── CAPTURAS_PENDIENTES.md   # Inventario final y limitaciones declaradas
│   ├── CIERRE_FINAL.md          # Alcance y cierre de la entrega
│   ├── INFORME_IEEE_BASE.md
│   ├── INFORME_EVIDENCIAS_BASE.md
│   ├── Informe_IEEE_Servidor_Bajo_Estres.(pdf|docx)   # Entregable E4
│   └── Informe_Evidencias_E5.(pdf|docx)               # Entregable E5
├── .env.example
├── docker-compose.yml
└── README.md
```

## Entregables y documentación

El PDF del curso solicita cinco entregables: aplicación web (E1), video narrado de al menos 10 minutos (E2), repositorio publicado (E3), artículo IEEE de al menos cuatro páginas (E4) e informe PDF de evidencias de monitoreo con los TXT generados (E5).

- **E1 y E3:** código y publicación en este repositorio.
- **E2:** video de ejecución y explicación en YouTube: **[https://youtu.be/cM2uzWRElpU](https://youtu.be/cM2uzWRElpU)**. Guion de referencia: [docs/GUION_VIDEO.md](docs/GUION_VIDEO.md).
- **E4:** artículo en formato IEEE: [PDF](docs/Informe_IEEE_Servidor_Bajo_Estres.pdf) · [Word](docs/Informe_IEEE_Servidor_Bajo_Estres.docx).
- **E5:** informe de evidencias de monitoreo con capturas etiquetadas y los registros `.txt` de `evidencias/registros/` como anexo: [PDF](docs/Informe_Evidencias_E5.pdf) · [Word](docs/Informe_Evidencias_E5.docx).

## Alcance de las mediciones

Las capturas y registros de `evidencias/` corresponden a dos tandas de pruebas (equipo con WSL 2, 4 núcleos lógicos y 3.83 GiB de RAM): la del 14 de diciembre de 2026 (reposo, estrés combinado y recuperación) y la del 17 de diciembre de 2026 (cada mecanismo web por separado con `pg_stat_activity` y `pg_locks`, `iostat` en recuperación y un intento de medida de gestión). Sus límites se documentan de forma explícita:

- La ejecución simultánea se intentó, pero un crasheo severo del equipo impidió conservar una captura completa y sincronizada. Se decidió no repetir el escenario.
- Se conserva la salida del notebook, pero no una corrida aislada con todas las métricas del sistema capturadas simultáneamente.
- No hay una medida de gestión con efecto de rendimiento atribuible. El script `renice` corregido identificó `jupyter-lab`, pero la acción registrada no demuestra una mejora bajo carga.
- Query Flood mostró 20 consultas activas en una de las corridas iniciales. En la corrida individual instrumentada final del 17 de diciembre terminó con 1 operación correcta y 24 errores. Las ejecuciones se distinguen en el informe E5.
- Los registros `.txt` del 17 de diciembre están en `evidencias/registros/` (inventario en la sección 5 del informe E5).

## Solución de problemas

- **Un servicio no inicia:** revise `docker compose ps` y `docker compose logs nombre_servicio`.
- **La aplicación no conecta con PostgreSQL:** confirme que el contenedor de PostgreSQL esté saludable y que las variables de `.env` coincidan con la configuración de la base de datos.
- **El dashboard no muestra datos de BD:** espere a que PostgreSQL esté listo y ejecute **Preparar base de datos**.
- **Jupyter no acepta el token:** consulte `JUPYTER_TOKEN` en el archivo local `.env`; si cambió el token, recree el contenedor de Jupyter.
- **La máquina se queda sin memoria:** detenga las cargas desde el dashboard y detenga el kernel de Jupyter. Reduzca la resolución del dataset antes de volver a entrenar.

## Alcance y seguridad

Este proyecto es un laboratorio académico, no un servicio endurecido para producción. Las rutas que activan carga no implementan autenticación. Mantenga los puertos enlazados a un entorno local controlado y no despliegue la aplicación abierta a redes públicas.


## Cierre de la entrega

El alcance final, la explicación del crasheo durante el intento simultáneo y las limitaciones aceptadas se documentan en [docs/CIERRE_FINAL.md](docs/CIERRE_FINAL.md). El inventario de evidencias queda cerrado en [docs/CAPTURAS_PENDIENTES.md](docs/CAPTURAS_PENDIENTES.md); las limitaciones descritas no son tareas pendientes de repetición.
