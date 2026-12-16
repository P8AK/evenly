// Evenly AI helper (Supabase Edge Function, Deno). Calls Groq (OpenAI-compatible chat API).
// Two jobs, both turn messy input into a draft the person checks before saving:
//   kind "text": "Dinner 2400 at Toit, Rohan only had 300" -> expense draft
//   kind "bill": photo of a restaurant bill -> items + total
// Secret needed: GROQ_API_KEY (Supabase dashboard -> Edge Functions -> Secrets).
// A Groq key (starts with gsk_) saved as ANTHROPIC_API_KEY also works, so an earlier setup needs no change.
// Supabase checks the caller's sign-in token before this runs (verify_jwt on by default).
const MODEL = "qwen/qwen3.8-27b"; // Groq vision + JSON mode model (console.groq.com/docs/vision)
const URL_ = "https://api.groq.com/openai/v1/chat/completions";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

function key() {
  const g = Deno.env.get("GROQ_API_KEY");
  if (g) return g.trim();
  const a = (Deno.env.get("ANTHROPIC_API_KEY") ?? "").trim();
  return a.startsWith("gsk_") ? a : "";
}

class AiError extends Error { constructor(public status: number) { super("ai " + status); } }

type Part = { type: "text"; text: string } | { type: "image_url"; image_url: { url: string } };

async function ask(content: Part[]) {
  const k = key();
  if (!k) throw new AiError(401);
  const res = await fetch(URL_, {
    method: "POST",
    headers: { "Authorization": "Bearer " + k, "Content-Type": "application/json" },
    body: JSON.stringify({
      model: MODEL,
      temperature: 0,
      max_completion_tokens: 3000,
      response_format: { type: "json_object" },
      messages: [
        { role: "system", content: "You turn messy expense input into JSON. Reply with one JSON object only, exactly in the shape asked for." },
        { role: "user", content },
      ],
    }),
  });
  if (!res.ok) throw new AiError(res.status);
  const data = await res.json();
  let text = String(data?.choices?.[0]?.message?.content ?? "");
  text = text.replace(/<think>[\s\S]*?<\/think>/g, "").trim();
  const a = text.indexOf("{"), b = text.lastIndexOf("}");
  return JSON.parse(text.slice(a, b + 1));
}

const num = (v: unknown) => { const n = typeof v === "number" ? v : parseFloat(String(v ?? "").replace(/[^\d.]/g, "")); return isFinite(n) ? n : 0; };

function cleanBill(o: any) {
  const items = (Array.isArray(o?.items) ? o.items : [])
    .map((x: any) => ({ name: String(x?.name ?? "").trim().slice(0, 40), qty: Math.max(1, Math.round(num(x?.qty)) || 1), price: num(x?.price) }))
    .filter((x: any) => x.name && x.price > 0)
    .slice(0, 30);
  return { place: String(o?.place ?? "").trim().slice(0, 60), items, total: num(o?.total) };
}

function cleanText(o: any) {
  const modes = ["equal", "except", "exact"], kinds = ["equal", "only", "extra", "double", "exact"];
  return {
    desc: String(o?.desc ?? "").slice(0, 60),
    amount: num(o?.amount),
    paidBy: String(o?.paidBy ?? ""),
    mode: modes.includes(o?.mode) ? o.mode : "equal",
    people: (Array.isArray(o?.people) ? o.people : []).slice(0, 30).map((p: any) => ({
      name: String(p?.name ?? ""),
      kind: kinds.includes(p?.kind) ? p.kind : "equal",
      value: p?.value == null ? null : num(p.value),
    })),
  };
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
        `Reply as JSON: {"desc": string, "amount": number, "paidBy": member name, "mode": "equal"|"except"|"exact", ` +
        `"people": [{"name": member name, "kind": "equal"|"only"|"extra"|"double"|"exact", "value": number or null}]}\n` +
        `Message: ${JSON.stringify(txt)}` }]);
      return json(cleanText(out));
    }
    if (body.kind === "bill") {
      const data = String(body.image ?? "");
      const mt = String(body.mediaType ?? "image/jpeg");
      if (!data || data.length > 5_500_000) return json({ error: "image missing or too large" }, 400);
      if (!["image/jpeg", "image/png", "image/webp"].includes(mt)) return json({ error: "unsupported image" }, 400);
      const out = await ask([
        { type: "text", text:
          "Read this restaurant or shop bill. List every ordered line as an item: name, qty, and price = the line total in rupees. " +
          "Leave subtotal, GST, CGST/SGST, service charge, discount and round-off lines out of items. " +
          "total is the final amount payable in rupees. place is the restaurant or shop name, or an empty string.\n" +
          'Reply as JSON: {"place": string, "items": [{"name": string, "qty": number, "price": number}], "total": number}' },
        { type: "image_url", image_url: { url: `data:${mt};base64,${data}` } },
      ]);
      return json(cleanBill(out));
    }
    return json({ error: "unknown kind" }, 400);
  } catch (e) {
    if (e instanceof AiError) return json({ error: e.status === 429 ? "busy" : "ai error", status: e.status }, e.status === 429 ? 429 : 502);
    return json({ error: "could not read" }, 422);
  }
});
