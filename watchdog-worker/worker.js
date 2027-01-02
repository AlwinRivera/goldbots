// GoldBots offline alarm on Cloudflare Workers (cron every 15 min).
// Same logic as watchdog.py, but Cloudflare cron triggers actually fire on time,
// unlike GitHub Actions schedules (which ran this only 1-2x a day).
// Secrets: TG_TOKEN, TG_CHAT_ID (wrangler secret put ...). Optional var STALE_MIN (default 20).

const ACCOUNTS = { XM: "aa", FTMO: "ab" };

function phtNow() {
  const d = new Date(Date.now() + 8 * 3600 * 1000); // shift to PHT, read with UTC getters
  return { wd: (d.getUTCDay() + 6) % 7, hm: d.getUTCHours() * 60 + d.getUTCMinutes(), d }; // wd: Mon=0
}

function inBotHours(name, { wd, hm }) {
  if (name === "FTMO") return (wd <= 4 && hm >= 7 * 60 + 55) || (wd >= 1 && wd <= 5 && hm <= 5 * 60 + 10);
  if (wd <= 4 && ((hm >= 6 * 60 + 55 && hm <= 16 * 60 + 10) || hm >= 21 * 60 + 20)) return true;
  return wd >= 1 && wd <= 5 && hm <= 70;
}

async function lastCheckin(env, lang) {
  const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/getMyShortDescription?language_code=${lang}`);
  if (!r.ok) throw new Error(`Telegram HTTP ${r.status}`);
  const parts = ((await r.json()).result?.short_description || "").split(/\s+/);
  if (parts[0] !== "hb" || !/^\d+$/.test(parts[1] || "")) return { t: null, extra: {} };
  const extra = Object.fromEntries(parts.slice(3).filter(p => p.includes("=")).map(p => p.split("=", 2)));
  return { t: Number(parts[1]), extra };
}

// heartbeat extras from the EAs: b=<balance> e=<equity> o=<open trades>
const fmtExtra = e => (e.b ? ` (balance $${e.b}, equity $${e.e ?? "?"}, open trades ${e.o ?? "?"})` : "");

async function send(env, text) {
  for (let i = 0; i < 3; i++) {
    const r = await fetch(`https://api.telegram.org/bot${env.TG_TOKEN}/sendMessage`, {
      method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: env.TG_CHAT_ID, text }),
    });
    if (r.ok) return;
    await new Promise(res => setTimeout(res, 2000 * (i + 1)));
  }
}

async function check(env, force = false) {
  const now = phtNow(), stale = Number(env.STALE_MIN || 20), out = [];
  for (const [name, lang] of Object.entries(ACCOUNTS)) {
    if (!force && !inBotHours(name, now)) { out.push(`${name}: outside bot hours`); continue; }
    const { t, extra } = await lastCheckin(env, lang);
    if (t === null) { out.push(`${name}: no check-in recorded`); continue; }
    const mins = Math.floor((Date.now() / 1000 - t) / 60);
    out.push(`${name}: last check-in ${mins} min ago${fmtExtra(extra)}`);
    if (mins < stale) continue;
    if (mins < stale + 15 || mins % 60 < 15) { // first detection, then about hourly
      const when = now.d.toISOString().slice(11, 16);
      await send(env, `⚠️ ${name} MT4 has not checked in for ${mins} minutes (${when} PHT).\n` +
        `Last known${fmtExtra(extra) || ": no details"}.\n` +
        "Likely: PC off/asleep, MT4 closed, internet or broker down, or AutoTrading switched off.\n" +
        "Open MT4 and check the smiling faces and the green AutoTrading button.");
    }
  }
  return out.join("\n");
}

export default {
  async scheduled(event, env, ctx) { ctx.waitUntil(check(env)); },
  // GET /?key=<CHECK_KEY> runs a forced check and shows the result (optional; set CHECK_KEY secret to enable)
  async fetch(req, env) {
    const key = new URL(req.url).searchParams.get("key");
    if (!env.CHECK_KEY || key !== env.CHECK_KEY) return new Response("not found", { status: 404 });
    return new Response(await check(env, true));
  },
};
