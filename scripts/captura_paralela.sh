#!/usr/bin/env bash
# Uso: scripts/captura_paralela.sh <nombre> <segundos>
NOMBRE=${1:?falta nombre}; SEG=${2:-120}
cd "$(dirname "$0")/.."
set -a; . ./.env; set +a
D=evidencias/registros/${NOMBRE}_$(date +%Y%m%d_%H%M%S); mkdir -p "$D"
psq() { docker exec estres_postgres psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "$1"; }
loop() { local end=$((SECONDS+SEG)); while [ $SECONDS -lt $end ]; do "$@"; sleep 2; done; }
f_stats() { date +%T; docker stats --no-stream; echo; }
f_lat() { date +%T; curl -s -o /dev/null -w "latencia=%{time_total}s http=%{http_code}\n" --max-time 10 http://localhost:3001/api/metrics; }
f_pg() { date +%T
  psq "SELECT pid,state,wait_event_type,wait_event,now()-query_start AS dur,left(query,70) AS consulta FROM pg_stat_activity WHERE datname=current_database() AND pid<>pg_backend_pid() AND state<>'idle' ORDER BY dur DESC;"
  psq "SELECT locktype,mode,granted,count(*) FROM pg_locks GROUP BY 1,2,3 ORDER BY 4 DESC;"; }
date '+%F %T' > "$D/hora_inicio.txt"
uptime > "$D/uptime_inicio.txt"
vmstat -t 2 $((SEG/2)) > "$D/vmstat.txt" &
iostat -xzt 2 $((SEG/2)) > "$D/iostat.txt" &
loop f_stats > "$D/docker_stats.txt" &
loop f_lat > "$D/latencia.txt" &
loop f_pg > "$D/pg_stat_activity_locks.txt" 2>&1 &
wait
uptime > "$D/uptime_fin.txt"; date '+%F %T' > "$D/hora_fin.txt"
echo "Listo: $D"
