import { Pool } from "pg";
import { createHash } from "crypto";

export type Mech = "http" | "query" | "insert" | "lock";
export interface Params { connections: number; duration: number; batchSize: number; holdMs: number; cpuIters: number }
export interface Run {
  active: boolean; stop: boolean; params: Params; startedAt: number;
  ok: number; err: number; totalMs: number; workers: number; pool?: Pool; timer?: NodeJS.Timeout;
}

// globalThis: Next.js puede cargar cada route handler en un módulo distinto; el estado debe ser único.
const g = globalThis as unknown as { __runs?: Partial<Record<Mech, Run>> };
g.__runs ??= {};
const runs = g.__runs;

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, Math.floor(v)));

// Query Flood: JOIN triple + self-join + agregación + percentil (CPU-bound en postgres).
const HEAVY_QUERY = `
SELECT p.category, o.customer_id % 200 AS bucket, count(*) AS n,
       sum(o.qty * p.price) AS revenue,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY o.qty * p.price) AS median
FROM stress_orders o
JOIN stress_products p ON p.id = o.product_id
JOIN stress_orders o2 ON o2.customer_id = o.customer_id
GROUP BY 1, 2 ORDER BY 4 DESC LIMIT 20`;

function task(mech: Mech, run: Run): () => Promise<void> {
  const p = run.params;
  switch (mech) {
    case "http": // HTTP Flood: cada petición ejecuta hashing síncrono -> bloquea el event loop de Node.
      return async () => {
        const r = await fetch(`http://127.0.0.1:${process.env.PORT || 3000}/api/ping?iters=${p.cpuIters}`, { cache: "no-store" });
        await r.text();
        if (!r.ok) throw new Error("http " + r.status);
      };
    case "query":
      return async () => { await run.pool!.query(HEAVY_QUERY); };
    case "insert": // Insert Flood: lotes grandes -> escritura masiva al WAL + fsync en cada COMMIT.
      return async () => {
        const n = p.batchSize, users: number[] = new Array(n), payloads: string[] = new Array(n);
        for (let i = 0; i < n; i++) {
          users[i] = Math.floor(Math.random() * 100000);
          payloads[i] = createHash("md5").update(String(Math.random())).digest("hex").repeat(4);
        }
        await run.pool!.query("INSERT INTO stress_events(user_id, payload) SELECT * FROM unnest($1::int[], $2::text[])", [users, payloads]);
      };
    case "lock": // Lock Contention: todas las transacciones actualizan la MISMA fila y la retienen.
      return async () => {
        const c = await run.pool!.connect();
        try {
          await c.query("BEGIN");
          await c.query("UPDATE stress_accounts SET balance = balance + 1 WHERE id = 1");
          await c.query("SELECT pg_sleep($1)", [p.holdMs / 1000]);
          await c.query("COMMIT");
        } catch (e) { await c.query("ROLLBACK").catch(() => {}); throw e; }
        finally { c.release(); }
      };
  }
}

async function worker(run: Run, fn: () => Promise<void>) {
  while (!run.stop) {
    const t = Date.now();
    try { await fn(); run.ok++; } catch { run.err++; await sleep(100); }
    run.totalMs += Date.now() - t;
  }
  run.workers--;
  if (run.workers === 0) { run.active = false; run.pool?.end().catch(() => {}); }
}

export function start(mech: Mech, input: Partial<Params>) {
  if (runs[mech]?.active) return runs[mech]!;
  const params: Params = {
    connections: clamp(input.connections ?? 20, 1, 90), // postgres max_connections por defecto = 100
    duration: clamp(input.duration ?? 60, 5, 900),
    batchSize: clamp(input.batchSize ?? 5000, 1, 100000),
    holdMs: clamp(input.holdMs ?? 500, 10, 10000),
    cpuIters: clamp(input.cpuIters ?? 50000, 1000, 5000000),
  };
  const run: Run = { active: true, stop: false, params, startedAt: Date.now(), ok: 0, err: 0, totalMs: 0, workers: 0 };
  if (mech !== "http") run.pool = new Pool({ connectionString: process.env.DATABASE_URL, max: params.connections, statement_timeout: 120000 });
  runs[mech] = run;
  run.timer = setTimeout(() => stop(mech), params.duration * 1000);
  const fn = task(mech, run);
  for (let i = 0; i < params.connections; i++) { run.workers++; void worker(run, fn); }
  return run;
}

export function stop(mech: Mech) {
  const r = runs[mech];
  if (!r) return;
  r.stop = true;
  if (r.timer) clearTimeout(r.timer);
}

export function status() {
  const out: Record<string, unknown> = {};
  for (const m of ["http", "query", "insert", "lock"] as Mech[]) {
    const r = runs[m];
    out[m] = r ? {
      active: r.active, ok: r.ok, err: r.err, params: r.params,
      avgMs: r.ok + r.err ? Math.round(r.totalMs / (r.ok + r.err)) : 0,
      remaining: r.active ? Math.max(0, r.params.duration - Math.floor((Date.now() - r.startedAt) / 1000)) : 0,
    } : { active: false, ok: 0, err: 0, avgMs: 0, remaining: 0 };
  }
  return out;
}
