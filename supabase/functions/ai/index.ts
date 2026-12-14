// Evenly AI helper (Supabase Edge Function, Deno).
// Two jobs, both turn messy input into a draft the person checks before saving:
//   kind "text": "Dinner 2400 at Toit, Rohan only had 300" -> expense draft
//   kind "bill": photo of a restaurant bill -> items + total
// Secret needed: ANTHROPIC_API_KEY (Supabase dashboard -> Edge Functions -> Secrets).
// Supabase checks the caller's sign-in token before this runs (verify_jwt on by default).
import Anthropic from "npm:@anthropic-ai/sdk";

const client = new Anthropic(); // reads ANTHROPIC_API_KEY
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

const TEXT_SCHEMA = {
  type: "object",
  properties: {
    desc: { type: "string" },
    amount: { type: "number" },
    paidBy: { type: "string" },
    mode: { type: "string", enum: ["equal", "except", "exact"] },
    people: {
      type: "array",
      items: {
        type: "object",
        properties: {
          name: { type: "string" },
          kind: { type: "string", enum: ["equal", "only", "extra", "double", "exact"] },
          value: { type: ["number", "null"] },
        },
        required: ["name", "kind", "value"],
        additionalProperties: false,
      },
    },
  },
  required: ["desc", "amount", "paidBy", "mode", "people"],
  additionalProperties: false,
};

const BILL_SCHEMA = {
  type: "object",
  properties: {
    place: { type: "string" },
    items: {
      type: "array",
      items: {
        type: "object",
        properties: { name: { type: "string" }, qty: { type: "number" }, price: { type: "number" } },
        required: ["name", "qty", "price"],
        additionalProperties: false,
      },
    },
    total: { type: "number" },
  },
  required: ["place", "items", "total"],
  additionalProperties: false,
};

async function ask(content: Anthropic.Beta.BetaContentBlockParam[], schema: Record<string, unknown>) {
  const res = await client.beta.messages.create({
    model: "claude-opus-5-5",
    max_tokens: 4000,
    betas: ["server-side-fallback-2026-07-01"],
    fallbacks: "default",
    output_config: { effort: "low", format: { type: "json_schema", schema } },
    messages: [{ role: "user", content }],
  });
  if (res.stop_reason === "refusal") throw new Error("refused");
  const text = res.content.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("");
  return JSON.parse(text);
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "POST only" }, 405);
  let body: Record<string, unknown>;
  try { body = await req.json(); } catch { return json({ error: "bad json" }, 400); }

  try {
    if (body.kind === "text") {
      const txt = String(body.text ?? "").slice(0, 600);
      const names = (Array.isArray(body.names) ? body.names : []).map(String).slice(0, 30);
      const writer = String(body.writer ?? "me").slice(0, 24);
      if (!txt) return json({ error: "empty" }, 400);
      const out = await ask([{ type: "text", text:
        `Turn a casual message about a shared expense among Indian friends into a draft expense.\n` +
        `The writer is ${writer} ("I", "me"). Group members: ${names.join(", ")}.\n` +
        `Amounts are in rupees. Default payer is the writer; default mode is equal; include only members who shared the cost.\n` +
        `Use mode "except" when most people split equally and a few were different: kind "only" (value = their whole share), "extra" (value = cost of their extra item), "double" (double share). Use kind "equal" for everyone else.\n` +
        `Use mode "exact" only when every person's amount is stated (kind "exact", value = rupees).\n` +
        `Message: ${JSON.stringify(txt)}` }], TEXT_SCHEMA);
      return json(out);
    }
    if (body.kind === "bill") {
      const data = String(body.image ?? "");
      const mt = String(body.mediaType ?? "image/jpeg");
      if (!data || data.length > 7_000_000) return json({ error: "image missing or too large" }, 400);
      if (!["image/jpeg", "image/png", "image/webp", "image/gif"].includes(mt)) return json({ error: "unsupported image" }, 400);
      const out = await ask([
        { type: "image", source: { type: "base64", media_type: mt as "image/jpeg", data } },
        { type: "text", text:
          "Read this restaurant or shop bill. List every ordered line as an item: name, qty, and price = the line total in rupees. " +
          "Leave subtotal, GST, CGST/SGST, service charge, discount and round-off lines out of items. " +
          "total is the final amount payable in rupees. place is the restaurant or shop name, or an empty string." },
      ], BILL_SCHEMA);
      return json(out);
    }
    return json({ error: "unknown kind" }, 400);
  } catch (e) {
    if (e instanceof Anthropic.RateLimitError) return json({ error: "busy" }, 429);
    if (e instanceof Anthropic.APIError) return json({ error: "ai error", status: e.status }, 502);
    return json({ error: "could not read" }, 422);
  }
});
