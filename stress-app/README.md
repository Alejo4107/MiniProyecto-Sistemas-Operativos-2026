# Stress Lab — aplicación de estrés web y PostgreSQL

Aplicación desarrollada con Next.js 14, App Router y TypeScript para el laboratorio académico de Sistemas Operativos de la Universidad del Valle, Sede Tuluá.

La aplicación genera carga controlada sobre el servidor web y PostgreSQL. Debe utilizarse únicamente en un entorno local de pruebas bajo control del equipo.

## Mecanismos implementados

| Mecanismo | Implementación | Recurso estudiado | Indicadores |
|---|---|---|---|
| HTTP Flood | Solicitudes concurrentes a `/api/ping`, que realiza hashing SHA-256 síncrono | CPU y event loop de Node.js | htop, Docker Stats y latencia del dashboard |
| Query Flood | SELECT con JOIN, agregaciones y percentil sobre datos semilla | CPU de PostgreSQL | htop y pg_stat_activity |
| Insert Flood | Inserciones por lotes en `stress_events` | Escritura del WAL y actividad de disco | iostat y Docker Stats |
| Lock Contention | Transacciones que actualizan una fila compartida y mantienen la transacción abierta | Esperas por bloqueos | pg_stat_activity y pg_locks |

## Integración con Docker Compose

La aplicación se construye desde el servicio `stress-app` definido en el `docker-compose.yml` de la raíz. No es necesario copiar fragmentos de configuración adicionales.

Desde la raíz del repositorio:

```bash
cp .env.example .env
docker compose up -d --build
```

Una vez PostgreSQL esté saludable, abra [http://localhost:3001](http://localhost:3001) y pulse **Preparar base de datos** una sola vez. Esta operación crea las tablas de prueba y carga datos semilla para las consultas.

## Dashboard y parámetros

Cada mecanismo puede iniciarse y detenerse individualmente. El panel permite configurar conexiones y duración; según el mecanismo también permite ajustar tamaño de lote, tiempo de retención o iteraciones de hashing.

Los valores se limitan en el motor para mantenerlos dentro de rangos definidos. La configuración por defecto es para pruebas controladas; aumente la carga gradualmente y supervise el anfitrión.

## Desarrollo local

Para trabajar fuera de Docker, instale dependencias y defina una URL de conexión PostgreSQL válida:

```bash
npm install
DATABASE_URL=postgresql://usuario:clave@localhost:5433/estres_db npm run dev
```

El puerto y las credenciales deben corresponder a la configuración local del entorno.

## Arquitectura del motor de carga

`lib/engine.ts` lanza cada mecanismo en un `worker_thread` (`lib/loadWorker.js`) con su propio event loop y pool `pg`; los contadores (`ok`, `err`, tiempo acumulado, bandera de parada) se comparten por `SharedArrayBuffer`. El worker respeta la duración por sí mismo, aunque el hilo principal esté saturado por el HTTP Flood. Antes el generador compartía el event loop con el servidor bajo prueba, lo que distorsionaba el Query Flood (consultas que no llegaban a completarse por saturación del cliente, no de PostgreSQL).

## Métricas

La ruta `/api/diagnostics` devuelve los estados de `pg_stat_activity`, las consultas no inactivas más antiguas y el número de locks no concedidos (se muestra en el panel). La ruta `/api/metrics` reporta una muestra de CPU, memoria, load average, número de CPU lógicas y contadores de actividad de PostgreSQL. La latencia que presenta el dashboard es el tiempo observado por el navegador al consultar la ruta de métricas; no equivale a una prueba independiente de latencia de todas las solicitudes de estrés.

## Consideraciones

- El límite de conexiones se aplica a cada mecanismo; no significa que la suma de todos los mecanismos pueda superar de forma segura el límite configurado en PostgreSQL.
- La ruta de control de estrés no implementa autenticación. No exponga la aplicación a Internet ni a redes no confiables.
- Los datos semilla y las inserciones de prueba ocupan almacenamiento. Para reiniciar completamente el laboratorio, tenga presente que eliminar volúmenes Docker elimina datos persistentes.
- Consulte la guía principal y los documentos de `docs/` para la secuencia de monitoreo, recuperación, informe y video.
