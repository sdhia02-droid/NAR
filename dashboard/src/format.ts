// French wording shared by the map and the panel.
import type { AgentMessage, Drivers } from "./api";

const nf1 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 1 });
const nf0 = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
export const num = (x: number, digits = 0) => (digits ? nf1 : nf0).format(x);
export const pct = (x: number, digits = 0) => `${num(x, digits)} %`;

/** Region and governorate names as French readers write them. */
export const place = (name: string) => (name === "El Kef" ? "Le Kef" : name);

export function longDate(iso: string) {
  return new Date(iso + "T12:00:00Z").toLocaleDateString("fr-FR", {
    weekday: "long", day: "numeric", month: "long", year: "numeric", timeZone: "UTC",
  });
}
export function shortDate(iso: string) {
  return new Date(iso + "T12:00:00Z").toLocaleDateString("fr-FR", { day: "numeric", month: "short", timeZone: "UTC" });
}
export const addDays = (iso: string, n: number) => {
  const d = new Date(iso + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
};

export interface Reason {
  key: string;
  text: string;
  deal?: boolean; // part of the negotiation between regions (request, offer, refuse, accept, final check)
}

/** The facts behind a forecast, in plain words, strongest first. Only values the model saw on the day before. */
export function reasons(d: Partial<Drivers>): Reason[] {
  const out: Reason[] = [];
  if ((d.fire_7d ?? 0) > 0) out.push({ key: "fire", text: "a brûlé cette semaine" });
  else if ((d.nb_fire_3d ?? 0) > 0) out.push({ key: "nb", text: `${num(d.nb_fire_3d!)} feu${d.nb_fire_3d! > 1 ? "x" : ""} voisin${d.nb_fire_3d! > 1 ? "s" : ""} en 3 jours` });
  if ((d.days_since_rain ?? 0) >= 10) out.push({ key: "rain", text: `${num(d.days_since_rain!)} jours sans pluie` });
  if ((d.vpd_max ?? 0) >= 2.5) out.push({ key: "vpd", text: `air très sec (${num(d.vpd_max!, 1)} kPa)` });
  if ((d.t_max_anom ?? 0) >= 2) out.push({ key: "heat", text: `${num(d.t_max!)} °C, +${num(d.t_max_anom!)} °C sur la normale` });
  else if ((d.t_max ?? 0) >= 35) out.push({ key: "heat", text: `${num(d.t_max!)} °C` });
  if ((d.wind_max ?? 0) >= 25) out.push({ key: "wind", text: `vent ${num(d.wind_max!)} km/h` });
  return out;
}

const AGENT: Record<string, string> = {
  clock: "Horloge", data_quality: "Qualité des données", forecaster: "Prévisionniste", verifier: "Vérificateur",
};
export const agentName = (a: string) => (a.startsWith("region:") ? place(a.slice(7)) : AGENT[a] ?? a);

export type Tone = "neutral" | "ask" | "yes" | "no" | "ok";
export interface FeedLine {
  id: string;
  at: number; // ms since the first message of the day
  tone: Tone;
  who: string;
  text: string;
  deal?: boolean; // part of the negotiation between regions (request, offer, refuse, accept, final check)
}

const units = (n: number) => `${n} unité${n > 1 ? "s" : ""}`;

/** Turns the day's agent messages into readable lines; plumbing messages are folded away. */
export function feed(messages: AgentMessage[]): FeedLine[] {
  if (!messages.length) return [];
  const t0 = Date.parse(messages[0].ts);
  const lines: FeedLine[] = [];
  let riskSent = 0;
  const offers = new Map<string, { unit_id: string; km: number }>(); // "lender>requester" -> offer
  for (const m of messages) {
    const c = m.content;
    const at = Date.parse(m.ts) - t0;
    const who = agentName(m.sender);
    const to = agentName(m.receiver);
    const base = { id: m.msg_id, at, who };
    switch (c.type) {
      case "data_ok":
        lines.push({ ...base, tone: "ok", text: `données complètes, ${c.n_forecasts} prévisions` });
        break;
      case "risk":
        riskSent += 1;
        if (riskSent === 4) lines.push({ ...base, tone: "neutral", text: `risque du jour envoyé aux 4 régions (${c.source === "model" ? "modèle" : "climatologie"})` });
        break;
      case "plan": {
        const a = (c.assignments as unknown[]).length;
        const u = (c.uncovered as unknown[]).length;
        lines.push({ ...base, tone: u ? "no" : "neutral", text: a ? `${units(a)} placée${a > 1 ? "s" : ""}${u ? `, ${u} cellule${u > 1 ? "s" : ""} sans patrouille` : ""}` : "aucune cellule à risque, unités à la base" });
        break;
      }
      case "patrol_request":
        lines.push({ ...base, tone: "ask", text: `demande une patrouille à ${to}` });
        break;
      case "offer": {
        const o = (c.offers as { unit_id: string; km: number }[])[0];
        offers.set(`${m.sender}>${m.receiver}`, o);
        lines.push({ ...base, tone: "neutral", text: `propose ${o.unit_id} à ${to} (${num(o.km)} km)` });
        break;
      }
      case "refuse":
        lines.push({ ...base, tone: "no", deal: true, text: `refuse : ${String(c.reason).startsWith("no spare unit") ? "aucune unité libre à 80 km" : c.reason}` });
        break;
      case "award":
      {
        // the requester accepts: told as one line from the lender's side, "Jendouba prête P-TABA-1 à Bizerte (74 km)"
        const o = offers.get(`${m.receiver}>${m.sender}`);
        lines.push(o
          ? { ...base, who: to, tone: "yes", deal: true, text: `prête ${o.unit_id} à ${who} (${num(o.km)} km)` }
          : { ...base, tone: "yes", deal: true, text: `accepte l'offre de ${to}` });
      }
        break;
      case "day_done":
        lines.push({ ...base, tone: c.consistent ? "ok" : "no", deal: true, text: c.consistent ? `plan vérifié : ${c.patrolled}/${c.high_risk_cells} cellules à risque élevé patrouillées` : "plan incohérent" });
        break;
    }
  }
  return lines;
}
