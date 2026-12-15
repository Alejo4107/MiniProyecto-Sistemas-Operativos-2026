import { Pool } from "pg";
export const dynamic = "force-dynamic";

// Crea las tablas y datos semilla (5k productos, 500k órdenes). Ejecutar una sola vez.
export async function POST() {
  const pool = new Pool({ connectionString: process.env.DATABASE_URL, max: 1 });
  try {
    await pool.query(`
      CREATE TABLE IF NOT EXISTS stress_products(id serial PRIMARY KEY, name text, category int, price numeric(10,2));
      CREATE TABLE IF NOT EXISTS stress_orders(id serial PRIMARY KEY, product_id int, customer_id int, qty int, created_at timestamptz DEFAULT now());
      CREATE TABLE IF NOT EXISTS stress_events(id bigserial PRIMARY KEY, user_id int, payload text, created_at timestamptz DEFAULT now());
      CREATE TABLE IF NOT EXISTS stress_accounts(id int PRIMARY KEY, balance bigint);
      INSERT INTO stress_accounts VALUES (1, 0) ON CONFLICT DO NOTHING;`);
    const { rows } = await pool.query("SELECT count(*)::int AS n FROM stress_products");
    if (rows[0].n === 0) {
      await pool.query(`
        INSERT INTO stress_products(name, category, price) SELECT 'prod_' || g, g % 50, (random()*500)::numeric(10,2) FROM generate_series(1,5000) g;
        INSERT INTO stress_orders(product_id, customer_id, qty) SELECT 1+(random()*4999)::int, 1+(random()*49999)::int, 1+(random()*9)::int FROM generate_series(1,500000);`);
    }
    return Response.json({ ok: true });
  } catch (e) {
    return Response.json({ ok: false, error: String(e) }, { status: 500 });
  } finally { await pool.end(); }
}
