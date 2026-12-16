// Supabase project URL and publishable (anon) key. The publishable key is safe to publish;
// the database rules in supabase/schema.sql decide what each person can see.
window.EVENLY_CONFIG = {
  url: "https://xedoyqfemaavrajyjnku.supabase.co",
  anonKey: "sb_publishable_OhXtOR-GzLRmgexr8miYxw_F_DsH6nU",
  ai: true, // AI edge function tested live 2026-12-16 (Groq)
  aiFunction: "swift-function" // the edge function's URL name in Supabase (deployed from supabase/functions/ai/index.ts)
};
