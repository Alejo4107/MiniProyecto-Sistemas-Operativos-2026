import { Pool } from "pg";

export const dynamic = "force-dynamic";

export async function GET() {
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, max: 1 });

  try {
    const states = await pool.query(`
      SELECT state, wait_event_type, count(*)::int AS count
      FROM pg_stat_activity
      WHERE datname = current_database()
      GROUP BY state, wait_event_type
      ORDER BY count DESC`);

    const longQueries = await pool.query(`
      SELECT pid,
             state,
             coalesce(wait_event_type, '') AS wait_event_type,
             extract(epoch FROM (now() - query_start))::numeric(12,3) AS seconds,
             left(query, 200) AS query
      FROM pg_stat_activity
      WHERE datname = current_database()
        AND state <> 'idle'
        AND pid <> pg_backend_pid()
      ORDER BY query_start ASC
      LIMIT 20`);

    const locks = await pool.query(`
      SELECT pid, relation::regclass::text AS relation, mode, granted
      FROM pg_locks
      WHERE NOT granted
      ORDER BY pid`);

    return Response.json({
      ok: true,
      states: states.rows,
      longQueries: longQueries.rows,
      locks: locks.rows,
    });
  } catch (error) {
    return Response.json({ ok: false, error: String(error) }, { status: 500 });
  } finally {
    await pool.end();
  }
}
