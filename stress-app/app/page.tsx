"use client";
import { useEffect, useState } from "react";

type Mech = "http" | "query" | "insert" | "lock";
const MECHS: { id: Mech; title: string; desc: string; extra?: "batchSize" | "holdMs" | "cpuIters" }[] = [
  { id: "http", title: "HTTP Flood", desc: "Peticiones concurrentes a /api/ping, que hashea de forma síncrona y satura el event loop de Node.", extra: "cpuIters" },
  { id: "query", title: "Query Flood", desc: "SELECT con JOINs, self-join y percentil sobre 500k órdenes: CPU del proceso postgres." },
  { id: "insert", title: "Insert Flood", desc: "INSERT por lotes con unnest: escritura masiva al WAL y espera de I/O.", extra: "batchSize" },
  { id: "lock", title: "Lock Contention", desc: "Transacciones que actualizan la misma fila y la retienen: estado lock wait.", extra: "holdMs" },
];
const LABEL = { batchSize: "Tamaño del lote", holdMs: "Retención (ms)", cpuIters: "Iteraciones hash" };
const DEF = { connections: 20, duration: 60, batchSize: 5000, holdMs: 500, cpuIters: 50000 };

type Metrics = { cpu: number; ram: number; load1: number; cores: number; db: { active: number; lockWait: number; total: number } | null };

export default function Dashboard() {
  const [params, setParams] = useState<Record<Mech, typeof DEF>>({ http: { ...DEF }, query: { ...DEF }, insert: { ...DEF }, lock: { ...DEF } });
  const [st, setSt] = useState<Record<string, any>>({});
  const [m, setM] = useState<Metrics | null>(null);
  const [lat, setLat] = useState(0);
  const [msg, setMsg] = useState("");
  const [diagnostics, setDiagnostics] = useState<{ states?: unknown[]; longQueries?: unknown[]; locks?: unknown[] } | null>(null);

  useEffect(() => {
    const tick = async () => {
      try {
        const t = performance.now();
        const mr = await fetch("/api/metrics", { cache: "no-store" });
        setM(await mr.json());
        setLat(Math.round(performance.now() - t)); // latencia observada por el cliente
        setSt(await (await fetch("/api/stress", { cache: "no-store" })).json());
        setDiagnostics(await (await fetch("/api/diagnostics", { cache: "no-store" })).json());
      } catch { /* servidor saturado: se reintenta */ }
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  const send = async (mechanism: string, action: "start" | "stop") => {
    const res = await fetch("/api/stress", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ mechanism, action, params: params[mechanism as Mech] }) });
    setSt(await res.json());
  };
  const setup = async () => {
    setMsg("Creando tablas y datos semilla…");
    const r = await (await fetch("/api/setup", { method: "POST" })).json();
    setMsg(r.ok ? "Base de datos lista." : "Error: " + r.error);
  };
  const upd = (id: Mech, k: string, v: string) => setParams((p) => ({ ...p, [id]: { ...p[id], [k]: Number(v) } }));

  const gauge = (label: string, val: string, pct?: number) => (
    <div className="gauge"><span>{label}</span><b>{val}</b>{pct !== undefined && <div className="bar"><i style={{ width: Math.min(100, pct) + "%" }} /></div>}</div>
  );

  return (
    <main>
      <h1>Stress Lab</h1>
      <p className="sub">Genera carga controlada sobre Next.js y PostgreSQL. Úsalo solo en tu entorno de laboratorio.</p>
      <div className="gauges">
        {gauge("CPU", (m?.cpu ?? 0) + "%", m?.cpu)}
        {gauge("RAM", (m?.ram ?? 0) + "%", m?.ram)}
        {gauge(`Load avg (${m?.cores ?? "?"} núcleos)`, (m?.load1 ?? 0).toFixed(2), m ? (m.load1 / m.cores) * 100 : 0)}
        {gauge("Conexiones activas", String(m?.db?.active ?? "—"))}
        {gauge("En lock wait", String(m?.db?.lockWait ?? "—"))}
        {gauge("Latencia del dashboard", lat + " ms")}
      </div>
      <div className="top">
        <button onClick={setup}>Preparar base de datos</button>
        <button className="stop" onClick={() => send("all", "stop")}>Detener todo</button>
        <span className="stat">{msg}</span>
      </div>
      <div className="grid">
        {MECHS.map((x) => {
          const s = st[x.id] ?? {};
          return (
            <section key={x.id} className={"card" + (s.active ? " on" : "")}>
              <h2>{x.title}</h2><p>{x.desc}</p>
              <div className="fields">
                <label>Conexiones<input type="number" value={params[x.id].connections} onChange={(e) => upd(x.id, "connections", e.target.value)} /></label>
                <label>Duración (s)<input type="number" value={params[x.id].duration} onChange={(e) => upd(x.id, "duration", e.target.value)} /></label>
                {x.extra && <label>{LABEL[x.extra]}<input type="number" value={params[x.id][x.extra]} onChange={(e) => upd(x.id, x.extra!, e.target.value)} /></label>}
              </div>
              <div className="row">
                <button disabled={s.active} onClick={() => send(x.id, "start")}>Iniciar</button>
                <button className="stop" disabled={!s.active} onClick={() => send(x.id, "stop")}>Detener</button>
                <span className="stat">{s.active ? `activo, quedan ${s.remaining}s · ` : ""}ok {s.ok ?? 0} · errores {s.err ?? 0} · promedio {s.avgMs ?? 0} ms</span>
              </div>
            </section>
          );
        })}
      </div>
    </main>
  );
}
