import { createHash } from "crypto";
export const dynamic = "force-dynamic";

// Endpoint objetivo del HTTP Flood: hashing síncrono que ocupa el event loop (CPU-bound).
export async function GET(req: Request) {
  const iters = Number(new URL(req.url).searchParams.get("iters") ?? 50000);
  let h: Buffer = Buffer.from("seed");
  for (let i = 0; i < iters; i++) h = createHash("sha256").update(h).digest();
  return Response.json({ ok: true, digest: h.toString("hex").slice(0, 16) });
}
