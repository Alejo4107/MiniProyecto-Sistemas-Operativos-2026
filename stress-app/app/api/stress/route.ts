import { start, stop, status, Mech } from "@/lib/engine";
export const dynamic = "force-dynamic";

const MECHS: Mech[] = ["http", "query", "insert", "lock"];

export async function GET() { return Response.json(status()); }

// Body: { mechanism: "http"|"query"|"insert"|"lock"|"all", action: "start"|"stop", params?: {...} }
export async function POST(req: Request) {
  const { mechanism, action, params } = await req.json();
  const targets: Mech[] = mechanism === "all" ? MECHS : MECHS.includes(mechanism) ? [mechanism] : [];
  if (!targets.length) return Response.json({ error: "mecanismo inválido" }, { status: 400 });
  for (const m of targets) action === "start" ? start(m, params ?? {}) : stop(m);
  return Response.json(status());
}
