# Stress Lab — Servidor de aplicaciones bajo estrés

Aplicación Next.js 14 (App Router + TypeScript) que genera carga controlada sobre el servidor web y PostgreSQL
para el mini-proyecto de Sistemas Operativos (Univalle, Tuluá). Usar solo en el entorno del laboratorio.

## Mecanismos
| Mecanismo | Qué hace | Recurso saturado | Dónde observarlo |
|---|---|---|---|
| HTTP Flood | N workers hacen fetch a `/api/ping` (hash SHA-256 síncrono) | CPU / event loop de Node | htop (node), docker stats |
| Query Flood | SELECT con 3 JOINs, agregación y percentil | CPU de postgres | htop (postgres), pg_stat_activity `active` |
| Insert Flood | INSERT por lotes con `unnest` | WAL / I/O de disco | iostat (%iowait, w/s), docker stats (Block I/O) |
| Lock Contention | Transacciones que actualizan la misma fila y la retienen con `pg_sleep` | Locks de fila | pg_stat_activity (`wait_event_type='Lock'`), pg_locks |

## Instalación
1. Copia la carpeta `stress-app/` junto a tu `docker-compose.yml` (haz un backup del compose antes).
2. Agrega el servicio de `docker-compose.snippet.yml` dentro de `services:` ajustando `DATABASE_URL`.
3. `docker compose up -d --build stress-app`
4. Abre `http://localhost:3001`, pulsa **Preparar base de datos** (una sola vez) y usa el dashboard.

## Desarrollo local
`npm install && DATABASE_URL=postgresql://user:pass@localhost:5432/db npm run dev`

## Notas
- Las conexiones por mecanismo están limitadas a 90 (`max_connections` de postgres = 100 por defecto).
- Cada mecanismo termina solo al cumplirse la duración o con **Detener**.
- Métricas: CPU%/RAM% leídos con `os` (en Docker reflejan el host), conexiones desde `pg_stat_activity`, latencia medida en el navegador.
