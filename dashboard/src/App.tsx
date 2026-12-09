import { useCallback, useEffect, useRef, useState } from "react";
import { API, loadBacktest, loadDay, loadHealth, loadSeason, type AgentMessage, type Backtest, type DayData, type SeasonDay } from "./api";
import { MapView, type Layers } from "./MapView";
import { TimeBar } from "./TimeBar";
import { Panel } from "./Panel";

const STEP_MS = 900; // one replayed day per 0.9 s: 121 days in under 2 minutes

/** The replayed season: June to September of the year the forecasts cover. */
function summer(first: string, last: string) {
  const y = first.slice(0, 4);
  const start = first > `${y}-06-01` ? first : `${y}-06-01`;
  const end = last < `${y}-09-30` ? last : `${y}-09-30`;
  return { start, end };
}

export default function App() {
  const [season, setSeason] = useState<SeasonDay[]>([]);
  const [index, setIndex] = useState(0);
  const [day, setDay] = useState<DayData | null>(null);
  const [playing, setPlaying] = useState(false);
  const [layers, setLayers] = useState<Layers>({ risk: true, fires: true, patrols: true });
  const [backtest, setBacktest] = useState<Backtest | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [live, setLive] = useState<AgentMessage[]>([]);
  const [connected, setConnected] = useState(false);

  // Season, backtest, and the opening day: the one where the most fires landed in high-risk cells.
  useEffect(() => {
    loadHealth()
      .then((h) => summer(h.risk_days.first, h.risk_days.last))
      .then(({ start, end }) => loadSeason(start, end))
      .then((days) => {
        setSeason(days);
        const open = days.reduce((b, d, i) => (d.fires_in_high > days[b].fires_in_high ? i : b), 0);
        setIndex(open);
      })
      .catch((e: Error) => setError(e.message));
    loadBacktest().then(setBacktest).catch(() => setBacktest(null));
  }, []);

  const date = season[index]?.date;
  useEffect(() => {
    if (!date) return;
    let alive = true;
    loadDay(date)
      .then((d) => {
        if (alive) {
          setDay(d);
          setError(null);
        }
      })
      .catch((e: Error) => alive && setError(e.message));
    for (let k = 1; k <= 3; k++) if (season[index + k]) loadDay(season[index + k].date).catch(() => {});
    return () => {
      alive = false;
    };
  }, [date, index, season]);

  // Replay: advance one day per step, stop at the end of the season.
  useEffect(() => {
    if (!playing) return;
    const t = window.setInterval(() => {
      setIndex((i) => {
        if (i + 1 >= season.length) {
          setPlaying(false);
          return i;
        }
        return i + 1;
      });
    }, STEP_MS);
    return () => window.clearInterval(t);
  }, [playing, season.length]);

  // Live agent messages (WebSocket /stream). Shown while agents are running; cleared when the day changes.
  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry: number | undefined;
    const open = () => {
      ws = new WebSocket(API.replace(/^http/, "ws") + "/stream");
      ws.onopen = () => setConnected(true);
      ws.onmessage = (e) => setLive((l) => [...l, JSON.parse(e.data) as AgentMessage].slice(-200));
      ws.onclose = () => {
        setConnected(false);
        retry = window.setTimeout(open, 3000);
      };
    };
    open();
    return () => {
      window.clearTimeout(retry);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, []);
  useEffect(() => setLive([]), [date]);

  const togglePlay = useCallback(() => {
    setPlaying((p) => {
      if (!p && index >= season.length - 1) setIndex(0);
      return !p;
    });
  }, [index, season.length]);

  // Keyboard for the presenter: space plays, arrows step a day.
  const keys = useRef({ togglePlay, n: season.length });
  keys.current = { togglePlay, n: season.length };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (t.tagName === "INPUT" || t.tagName === "BUTTON") return;
      if (e.key === " ") {
        e.preventDefault();
        keys.current.togglePlay();
      } else if (e.key === "ArrowRight") setIndex((i) => Math.min(keys.current.n - 1, i + 1));
      else if (e.key === "ArrowLeft") setIndex((i) => Math.max(0, i - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="flex h-full flex-col lg:flex-row">
      <main className="relative h-[75vh] min-w-0 shrink-0 lg:h-full lg:flex-1" aria-label="Carte du risque d'incendie">
        <MapView day={day} layers={layers} />
        <div className="pointer-events-none absolute top-4 left-4 max-w-[calc(100%-5rem)] rounded-xl border border-rule bg-paper/95 px-4 py-3">
          <h1 className="text-[1.15rem] font-bold leading-tight">Où le feu risque-t-il de prendre ?</h1>
          <p className="text-[0.85rem] text-ink-2">Chaque carré : 0,25° (≈ 25 km). Prévision faite la veille.</p>
          <p className="mt-0.5 hidden text-[0.75rem] text-ink-3 lg:block">Feux : satellite VIIRS (FIRMS) · météo : Open-Meteo (ERA5) · unités et bases simulées</p>
        </div>
        <div className="pointer-events-none absolute top-4 right-14 hidden rounded-xl md:block border border-rule bg-paper px-4 py-3 text-[0.85rem]">
          <div className="mb-1.5 font-semibold">Légende</div>
          <ul className="space-y-1">
            <li className="flex items-center gap-2"><span className="size-3.5 rounded-sm bg-high" />Risque élevé (10 % des cellules, rang affiché)</li>
            <li className="flex items-center gap-2"><span className="size-3.5 rounded-sm bg-elevated" />Risque modéré (20 % suivants)</li>
            <li className="flex items-center gap-2"><span className="size-3.5 rounded-sm bg-low/60" />Risque faible</li>
            <li className="flex items-center gap-2"><span className="size-3.5 rounded-full border-2 border-paper bg-fire ring-1 ring-fire" />Feu observé ce jour</li>
            <li className="flex items-center gap-2"><span className="size-3.5 rounded-full border-2 border-paper bg-patrol ring-1 ring-patrol" />Patrouille (simulée), reliée à sa base<span className="size-3 rounded-full border-2 border-patrol bg-paper" /></li>
          </ul>
        </div>
        <div className="pointer-events-none absolute inset-x-4 bottom-10 md:bottom-8">
          <TimeBar days={season} index={index} playing={playing} onIndex={setIndex} onPlay={togglePlay} />
        </div>
      </main>
      <Panel day={day} layers={layers} onLayers={setLayers} backtest={backtest} live={live} connected={connected} error={error} />
    </div>
  );
}
