# Servidor de Aplicaciones Bajo Estrés

Mini-proyecto de Sistemas Operativos — Universidad del Valle, Sede Tuluá.
Cuatro contenedores Docker independientes sobre la red `red_estres`:

| Contenedor | Servicio | URL |
|---|---|---|
| estres_app | Next.js 14 (dashboard y generador de carga) | http://localhost:3001 |
| estres_postgres | PostgreSQL 16 | localhost:5433 |
| estres_pgadmin | PgAdmin 4 | http://localhost:5050 |
| estres_jupyter | JupyterLab (notebook de entrenamiento) | http://localhost:8888 |

## Instalación
1. `cp .env.example .env` y edita las claves.
2. `docker compose up -d --build`
3. Abre http://localhost:3001 y pulsa **Preparar base de datos** (una vez).
4. Jupyter: http://localhost:8888/?token=<JUPYTER_TOKEN>; el notebook está en `work/`.

## Mecanismos de estrés
HTTP Flood (CPU/event loop de Node), Query Flood (CPU de postgres), Insert Flood (WAL/I/O de disco), Lock Contention (locks de fila). Detalle en `stress-app/README.md`.

## Evidencias
Capturas y archivos `.txt` de monitoreo en `evidencias/`.
