import os from "os";
import { Pool } from "pg";
export const dynamic = "force-dynamic";

const g = globalThis as unknown as { __cpu?: { idle: number; total: number }; __mpool?: Pool };

function sample() {
  let idle = 0, total = 0;
  for (const c of os.cpus()) { const t = c.times; idle += t.idle; total += t.user + t.nice + t.sys + t.idle + t.irq; }
  return { idle, total };
}

export async function GET() {
  const now = sample(), prev = g.__cpu ?? now;
  g.__cpu = now;
  const dt = now.total - prev.total;
  const cpu = dt > 0 ? Math.round((1 - (now.idle - prev.idle) / dt) * 1000) / 10 : 0;
  const ram = Math.round((1 - os.freemem() / os.totalmem()) * 1000) / 10;

  let db: { active: number; lockWait: number; total: number } | null = null;
  try {
    g.__mpool ??= new Pool({ connectionString: process.env.DATABASE_URL, max: 2 });
    const { rows } = await g.__mpool.query(`
      SELECT count(*) FILTER (WHERE state='active' AND pid <> pg_backend_pid())::int AS active,
             count(*) FILTER (WHERE wait_event_type='Lock')::int AS lock_wait,
             count(*)::int AS total
      FROM pg_stat_activity WHERE datname = current_database()`);
    db = { active: rows[0].active, lockWait: rows[0].lock_wait, total: rows[0].total };
  } catch { /* BD no disponible */ }

  return Response.json({ cpu, ram, load1: os.loadavg()[0], cores: os.cpus().length, db });
}
