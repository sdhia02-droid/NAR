import { Pause, Play } from "lucide-react";
import type { SeasonDay } from "./api";
import { longDate, num, shortDate } from "./format";

interface Props {
  days: SeasonDay[];
  index: number;
  playing: boolean;
  onIndex: (i: number) => void;
  onPlay: () => void;
}

/** The summer replay: one bar per day (fires observed, the part in high-risk cells darker), a real range input on top. */
export function TimeBar({ days, index, playing, onIndex, onPlay }: Props) {
  const max = Math.max(1, ...days.map((d) => d.fires));
  const months = days.map((d, i) => ({ i, d })).filter(({ d }) => d.date.endsWith("-01") || d === days[0]);
  const cur = days[index];
  return (
    <div className="pointer-events-auto flex items-end gap-3 rounded-xl md:gap-4 border border-rule bg-paper/95 px-4 pt-3 pb-2">
      <button
        type="button"
        onClick={onPlay}
        aria-label={playing ? "Mettre en pause la rediffusion" : "Rejouer l'été jour par jour"}
        className="mb-6 grid size-11 shrink-0 place-items-center rounded-full bg-ink text-paper transition-colors hover:bg-patrol"
      >
        {playing ? <Pause size={20} fill="currentColor" /> : <Play size={20} fill="currentColor" className="translate-x-px" />}
      </button>
      <div className="mb-6 w-16 shrink-0 sm:w-44">
        <div className="text-[0.8rem] text-ink-3"><span className="sm:hidden">Jour</span><span className="hidden sm:inline">Jour rejoué</span></div>
        <div className="text-[0.85rem] font-semibold leading-tight first-letter:uppercase sm:hidden">{cur ? shortDate(cur.date) : "…"}</div>
        <div className="hidden text-[1.05rem] font-semibold leading-tight first-letter:uppercase sm:block">{cur ? longDate(cur.date) : "…"}</div>
      </div>
      <div className="relative min-w-0 flex-1">
        <div className="flex h-[3.25rem] items-end gap-px" aria-hidden>
          {days.map((d, i) => (
            <div key={d.date} className="relative flex h-full flex-1 flex-col justify-end">
              <div
                className={i === index ? "bg-ink" : "bg-fire/30"}
                style={{ height: `${(100 * (d.fires - d.fires_in_high)) / max}%` }}
              />
              <div className={i === index ? "bg-ink" : "bg-fire"} style={{ height: `${(100 * d.fires_in_high) / max}%` }} />
            </div>
          ))}
        </div>
        <input
          type="range"
          className="day-range absolute inset-x-0 top-0 h-[3.25rem] w-full"
          min={0}
          max={Math.max(0, days.length - 1)}
          value={index}
          onChange={(e) => onIndex(Number(e.target.value))}
          aria-label="Choisir le jour"
          aria-valuetext={cur ? `${longDate(cur.date)}, ${cur.fires} feux observés` : undefined}
        />
        <div className="relative mt-1 h-5 text-[0.75rem] text-ink-3">
          {months.map(({ i, d }) => (
            <span key={d.date} className="absolute -translate-x-0" style={{ left: `${(100 * i) / days.length}%` }}>
              {shortDate(d.date)}
            </span>
          ))}
        </div>
      </div>
      <div className="mb-6 hidden w-40 shrink-0 text-[0.8rem] leading-snug text-ink-2 xl:block">
        <div className="flex items-center gap-2"><span className="size-2.5 rounded-sm bg-fire" />feux en cellule à risque élevé</div>
        <div className="flex items-center gap-2"><span className="size-2.5 rounded-sm bg-fire/30" />autres feux</div>
        {cur && <div className="mt-1 font-semibold text-ink">{num(cur.fires)} feu{cur.fires > 1 ? "x" : ""} ce jour</div>}
      </div>
    </div>
  );
}
