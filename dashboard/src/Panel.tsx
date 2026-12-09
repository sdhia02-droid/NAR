import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Flame, Grid3x3, Radio, Truck } from "lucide-react";
import type { AgentMessage, Backtest, BacktestRow, DayData } from "./api";
import { feed, longDate, num, pct, place, reasons, type Tone } from "./format";
import type { Layers } from "./MapView";

const TONE: Record<Tone, string> = {
  neutral: "text-ink-2",
  ask: "text-patrol",
  yes: "text-ok",
  no: "text-high",
  ok: "text-ok",
};

const STRATEGIES: { id: string; label: string }[] = [
  { id: "FIXED", label: "Bases fixes" },
  { id: "CLIMATOLOGY", label: "Climatologie" },
  { id: "NAR", label: "NAR" },
  { id: "PREVENT3", label: "NAR prévention" },
];

function Section({ title, aside, children, className = "" }: { title: string; aside?: React.ReactNode; children: React.ReactNode; className?: string }) {
  return (
    <section className={`border-t border-rule px-6 pt-3.5 pb-4 ${className}`}>
      <div className="mb-3 flex items-baseline justify-between gap-3 whitespace-nowrap">
        <h2 className="text-[1.05rem] font-bold">{title}</h2>
        {aside}
      </div>
      {children}
    </section>
  );
}

function LayerToggle({ on, onClick, icon, label, swatch }: { on: boolean; onClick: () => void; icon: React.ReactNode; label: string; swatch: string }) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={on}
      onClick={onClick}
      className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[0.8rem] font-medium transition-colors ${
        on ? "border-ink bg-ink text-paper" : "border-rule bg-paper text-ink-3 hover:border-ink-3"
      }`}
    >
      <span className={`grid size-4 place-items-center rounded-sm ${on ? swatch : "bg-rule"}`}>{icon}</span>
      {label}
    </button>
  );
}

interface Props {
  day: DayData | null;
  layers: Layers;
  onLayers: (l: Layers) => void;
  backtest: Backtest | null;
  live: AgentMessage[];
  connected: boolean;
  error: string | null;
}

// Paired gain "+18.5 [8.4, 28.3]" (percentage points, 95 % interval): proven only if the whole interval is above 0.
function gain(g?: string) {
  const m = g?.match(/^([+-]?[\d.]+) \[([+-]?[\d.]+), ([+-]?[\d.]+)\]$/);
  return m ? { pts: Math.round(Number(m[1])), proven: Number(m[2]) > 0 } : null;
}

// The sentence under the bars says only what the paired test supports (D45).
function verdict(r: BacktestRow | undefined, subset: "all" | "new_ignitions") {
  const vsFixed = gain(r?.vs_FIXED);
  const vsClim = gain(r?.vs_CLIMATOLOGY);
  if (!r || !vsFixed || !vsClim) return "";
  const who = subset === "all" ? "NAR" : "Le mode prévention";
  const part = (x: { pts: number; proven: boolean }, base: string) =>
    `${x.pts > 0 ? "+" : ""}${x.pts} pts face ${base} (${x.proven ? "écart prouvé" : "non prouvé"})`;
  return `${who} : ${part(vsFixed, "aux bases fixes")}, ${part(vsClim, "à la climatologie")}.`;
}

export function Panel({ day, layers, onLayers, backtest, live, connected, error }: Props) {
  const [subset, setSubset] = useState<"all" | "new_ignitions">("all");

  const high = useMemo(() => (day ? day.risk.features.filter((f) => f.properties.risk_class === "high") : []), [day]);
  const firesInHigh = day ? day.risk.features.filter((f) => f.properties.observed_fire && f.properties.risk_class === "high").length : 0;
  const nFires = day ? day.risk.features.filter((f) => f.properties.observed_fire).length : 0;
  // The negotiation between regions is the agents' story; setup lines (data check, units placed) are summed up above the feed.
  const lines = useMemo(() => {
    const all = feed(live.length ? live : day?.messages ?? []);
    const deals = all.filter((l) => l.deal);
    // plan check, then loans between regions, then refusals: what a jury needs first
    const rank = (l: (typeof all)[number]) => (l.text.startsWith("plan") ? 0 : l.tone === "yes" ? 1 : 2);
    return deals.length ? [...deals].sort((a, b) => rank(a) - rank(b)) : all;
  }, [day, live]);
  const units = day?.decisions?.features ?? [];
  const patrolling = units.filter((u) => u.properties.cell_id).length;
  const lent = units.filter((u) => u.properties.status.startsWith("lent")).length;

  const rows = backtest?.rows.filter((r) => r.fires === subset) ?? [];
  const best = rows.reduce((b, r) => (r.covered_20km_pct > (b?.covered_20km_pct ?? -1) ? r : b), rows[0]);
  const year = backtest?.period.start.slice(0, 4);

  return (
    // On a large screen the whole panel fits without scrolling (header, risk, backtest; the agents' feed takes what is left).
    <aside className="flex w-full shrink-0 flex-col border-rule bg-paper lg:h-full lg:w-[27rem] lg:overflow-hidden lg:border-l [&>*]:shrink-0">
      <header className="px-6 pt-4 pb-3">
        <div className="flex items-baseline gap-3">
          <span className="text-[1.9rem] font-extrabold tracking-[-0.02em] text-high">NAR</span>
          <span className="text-[0.95rem] leading-tight text-ink-2">Risque d'incendie et patrouilles<br />Nord de la Tunisie, grille de 0,25°</span>
        </div>
        <div className="mt-4 flex gap-1.5" aria-label="Couches de la carte">
          <LayerToggle on={layers.risk} onClick={() => onLayers({ ...layers, risk: !layers.risk })} icon={<Grid3x3 size={12} className="text-paper" />} label="Risque prévu" swatch="bg-high" />
          <LayerToggle on={layers.fires} onClick={() => onLayers({ ...layers, fires: !layers.fires })} icon={<Flame size={12} className="text-paper" />} label="Feux observés" swatch="bg-fire" />
          <LayerToggle on={layers.patrols} onClick={() => onLayers({ ...layers, patrols: !layers.patrols })} icon={<Truck size={12} className="text-paper" />} label="Patrouilles" swatch="bg-patrol" />
        </div>
        <ul className="mt-3 flex flex-wrap gap-x-3 gap-y-1 text-[0.75rem] text-ink-2 md:hidden" aria-label="Légende">
          <li className="flex items-center gap-1"><span className="size-2.5 rounded-sm bg-high" />élevé</li>
          <li className="flex items-center gap-1"><span className="size-2.5 rounded-sm bg-elevated" />modéré</li>
          <li className="flex items-center gap-1"><span className="size-2.5 rounded-sm bg-low/60" />faible</li>
          <li className="flex items-center gap-1"><span className="size-2.5 rounded-full bg-fire" />feu</li>
          <li className="flex items-center gap-1"><span className="size-2.5 rounded-full bg-patrol" />patrouille</li>
        </ul>
      </header>

      {error && (
        <div role="alert" className="mx-6 mb-4 rounded-lg border border-high bg-high/5 px-4 py-3 text-[0.9rem] text-ink">
          <b>L'API ne répond pas.</b> Lancez-la avec <code className="text-[0.85em]">uvicorn main:app --app-dir api</code>, puis rechargez. ({error})
        </div>
      )}

      <Section title={`${high.length} cellules en risque élevé`} aside={<span className="text-[0.8rem] text-ink-3">top 10 %</span>}>
        <p className="mb-2.5 text-[0.9rem] text-ink-2">
          Pour le <b className="font-semibold text-ink">{day ? longDate(day.risk.date) : "…"}</b>, prévu la veille (météo et feux récents).
        </p>
        <ol className="space-y-2.5">
          {high.slice(0, 3).map((c) => {
            const why = reasons(c.properties.drivers).slice(0, 2);
            return (
              <li key={c.properties.cell_id} className="flex gap-3">
                <span className="grid size-7 shrink-0 place-items-center rounded-md bg-high text-[0.85rem] font-bold text-paper">{c.properties.rank}</span>
                <div className="min-w-0">
                  <div className="font-semibold leading-tight">
                    {place(c.properties.governorate)}
                    {c.properties.observed_fire ? <span className="ml-2 text-[0.8rem] font-bold text-fire">feu observé</span> : null}
                  </div>
                  <div className="text-[0.85rem] text-ink-2">{why.length ? why.map((r) => r.text).join(" · ") : "conditions sèches de saison"}</div>
                </div>
              </li>
            );
          })}
        </ol>
        <p className="mt-2.5 rounded-lg bg-ground px-3 py-1.5 text-[0.88rem]">
          {nFires === 0 ? "Aucun feu observé ce jour." : (
            <><b>{nFires} feu{nFires > 1 ? "x" : ""} observé{nFires > 1 ? "s" : ""}</b> ce jour, dont <b>{firesInHigh}</b> dans une cellule prévue à risque élevé.</>
          )}
        </p>
      </Section>

      <Section title={`Évaluation sur l'été ${year ?? ""}`}>
        <div role="tablist" aria-label="Quels feux" className="mb-2.5 inline-flex rounded-lg border border-rule p-0.5 text-[0.85rem]">
          {([["all", "Tous les feux"], ["new_ignitions", "Nouveaux départs"]] as const).map(([k, label]) => (
            <button
              key={k}
              role="tab"
              aria-selected={subset === k}
              onClick={() => setSubset(k)}
              className={`rounded-md px-3 py-1 font-medium transition-colors ${subset === k ? "bg-ink text-paper" : "text-ink-2 hover:text-ink"}`}
            >
              {label}
            </button>
          ))}
        </div>
        <p className="mb-3 text-[0.9rem] text-ink-2">
          {rows[0] ? num(rows[0].n) : "…"} {subset === "all" ? "feux" : "nouveaux départs"} : part avec une patrouille à moins de 20 km (13 unités, intervalle à 95 %).
        </p>
        <div className="space-y-2">
          {STRATEGIES.map(({ id, label }) => {
            const r = rows.find((x) => x.strategy === id);
            if (!r) return null;
            const isBest = r === best;
            return (
              <div key={id} className="grid grid-cols-[7.5rem_1fr_3.2rem] items-center gap-3 text-[0.9rem]">
                <span className={isBest ? "font-bold" : "text-ink-2"}>{label}</span>
                <div className="relative h-4 rounded-sm bg-ground" aria-hidden>
                  <motion.div
                    className={`h-full rounded-sm ${isBest ? "bg-patrol" : "bg-ink-3/45"}`}
                    initial={false}
                    animate={{ width: `${r.covered_20km_pct}%` }}
                    transition={{ duration: 0.5, ease: [0.16, 1, 0.3, 1] }}
                  />
                  <div className="absolute top-1/2 h-px bg-ink" style={{ left: `${r.ci95_low}%`, width: `${r.ci95_high - r.ci95_low}%` }} />
                  <div className="absolute top-0.5 bottom-0.5 w-px bg-ink" style={{ left: `${r.ci95_low}%` }} />
                  <div className="absolute top-0.5 bottom-0.5 w-px bg-ink" style={{ left: `${r.ci95_high}%` }} />
                </div>
                <span className={`text-right ${isBest ? "font-bold" : ""}`}>{pct(r.covered_20km_pct)}</span>
              </div>
            );
          })}
        </div>
        <p className="mt-2 text-[0.85rem] text-ink-2">
          {verdict(rows.find((x) => x.strategy === (subset === "all" ? "NAR" : "PREVENT3")), subset)}
        </p>
      </Section>

      <Section
        className="flex min-h-0 flex-col lg:!shrink lg:flex-1"
        title="Patrouilles des agents"
        aside={
          <span className={`flex items-center gap-1.5 text-[0.8rem] ${connected ? "text-ok" : "text-ink-3"}`}>
            <Radio size={14} /> {connected ? (live.length ? "en direct" : "flux connecté") : "hors ligne"}
          </span>
        }
      >
        <p className="mb-2 text-[0.88rem] text-ink-2">
          13 unités <b className="font-semibold text-ink">simulées</b> · {patrolling} en patrouille{lent ? ` · ${lent} prêtée${lent > 1 ? "s" : ""} entre régions` : ""} · {units.length - patrolling} à la base
        </p>
        <ol
          className="max-h-[18rem] min-h-0 flex-1 space-y-1.5 overflow-y-auto pr-1 text-[0.88rem] [mask-image:linear-gradient(black_calc(100%-2rem),transparent)] lg:max-h-none"
          aria-live="polite"
        >
          <AnimatePresence initial={false}>
            {lines.map((l) => (
              <motion.li
                key={l.id}
                layout="position"
                initial={{ opacity: 0, y: -6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25, ease: [0.16, 1, 0.3, 1] }}
              >
                <span>
                  <b className="font-semibold">{l.who}</b> <span className={TONE[l.tone]}>{l.text}</span>
                </span>
              </motion.li>
            ))}
          </AnimatePresence>
          {!lines.length && <li className="text-ink-3">Aucun message des agents pour ce jour.</li>}
        </ol>
      </Section>

      <footer className="mt-auto border-t lg:hidden border-rule px-6 py-3 text-[0.75rem] text-ink-3">
        Données {year ? `de l'été ${year}` : ""} · feux : satellite VIIRS (FIRMS) · météo : Open-Meteo (ERA5) · unités et bases simulées
      </footer>
    </aside>
  );
}
