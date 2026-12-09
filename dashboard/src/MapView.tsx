import { useMemo, useState } from "react";
import Map, { useControl, NavigationControl } from "react-map-gl/maplibre";
import type { StyleSpecification } from "maplibre-gl";
import { MapboxOverlay, type MapboxOverlayProps } from "@deck.gl/mapbox";
import { GeoJsonLayer, ScatterplotLayer, LineLayer, TextLayer } from "@deck.gl/layers";
import type { PickingInfo } from "@deck.gl/core";
import type { CellProps, DayData, FireProps, UnitProps, Feature } from "./api";
import { num, place, reasons } from "./format";

export interface Layers {
  risk: boolean;
  fires: boolean;
  patrols: boolean;
}

const BASEMAP = "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json";
// Offline fallback: no tiles, the grid still reads on the plain ground.
const PLAIN: StyleSpecification = {
  version: 8,
  sources: {},
  layers: [{ id: "ground", type: "background", paint: { "background-color": "#e9eef2" } }],
};

const FILL: Record<CellProps["risk_class"], [number, number, number, number]> = {
  high: [215, 48, 31, 200],
  elevated: [242, 193, 78, 185],
  low: [155, 196, 138, 70],
};
const REDUCED = typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const ms = (d: number) => (REDUCED ? 0 : d);
/** Map marks follow the root font size (clamped 14–18 px), so ranks and markers grow on the projector like the text does. */
const S = typeof window !== "undefined" ? parseFloat(getComputedStyle(document.documentElement).fontSize) / 16 : 1;
/** The four patrol regions, labelled on their outer edge (sea, border, southern edge) where fires and patrols never sit. */
type Region = { name: string; pos: [number, number]; anchor: "start" | "middle" | "end" };
const REGIONS: Region[] = [
  { name: "Bizerte", pos: [9.62, 37.43], anchor: "middle" },
  { name: "Béja", pos: [9.5, 36.375], anchor: "middle" },
  { name: "Jendouba", pos: [8.1, 36.62], anchor: "end" },
  { name: "Le Kef", pos: [8.1, 35.95], anchor: "end" },
];
/** Positron's own town labels inside the grid (e.g. "Al-Kef") would duplicate the region names. */
const REGION_BOX = {
  type: "Polygon",
  coordinates: [[[8.1, 35.6], [10.12, 35.6], [10.12, 37.4], [8.1, 37.4], [8.1, 35.6]]],
};
const HIDDEN_LABELS = ["place_town", "place_villages", "place_hamlet", "place_suburbs"];
const WIDE = typeof window !== "undefined" && window.innerWidth >= 768; // region names crowd the small map on a phone

/** A unit patrols a whole 25 km cell; draw it in the cell's lower-right part so a fire at the centre stays visible. */
const beside = ([lon, lat]: [number, number]): [number, number] => [lon + 0.07, lat - 0.06];

function DeckOverlay(props: MapboxOverlayProps) {
  const overlay = useControl<MapboxOverlay>(() => new MapboxOverlay(props));
  overlay.setProps(props);
  return null;
}

type Cell = Feature<CellProps>;
type Fire = Feature<FireProps, { type: "Point"; coordinates: [number, number] }>;
type Unit = Feature<UnitProps, { type: "Point"; coordinates: [number, number] }>;

function tooltip(info: PickingInfo) {
  const o = info.object as Cell | Fire | Unit | undefined;
  if (!o) return null;
  const style = {
    background: "#fff", color: "#1d2630", border: "1px solid #cbd3db", borderRadius: "8px", padding: "10px 12px",
    font: "500 14px/1.45 'Public Sans Variable', system-ui", maxWidth: "280px",
  };
  const p = o.properties as Partial<CellProps & FireProps & UnitProps>;
  if (info.layer?.id === "cells") {
    const c = p as CellProps;
    const why = reasons(c.drivers).map((r) => `<li>${r.text}</li>`).join("");
    return {
      style,
      html: `<b>${place(c.governorate)}</b> · rang ${c.rank} sur 98<br>Probabilité de feu prévue : ${num(c.risk * 100, 1)} %` +
        (why ? `<ul style="margin:6px 0 0;padding-left:18px">${why}</ul>` : "") +
        (c.observed_fire ? `<div style="margin-top:6px;color:#b10026;font-weight:700">Feu observé ce jour</div>` : ""),
    };
  }
  if (info.layer?.id === "fires") {
    const f = p as FireProps;
    return { style, html: `<b>Feu observé</b> · ${place(f.governorate)}<br>${f.n_det} détection${f.n_det > 1 ? "s" : ""} satellite VIIRS` };
  }
  if (info.layer?.id === "units") {
    const u = p as UnitProps;
    const st = u.status === "at base" ? "à la base" : u.status === "patrolling" ? "en patrouille" : `prêtée à ${place(u.status.slice(8))}`;
    return { style, html: `<b>${u.unit_id}</b> (simulée)<br>Base : ${u.base_name} · ${st}${u.km_from_base ? ` · ${num(u.km_from_base)} km` : ""}` };
  }
  return null;
}

export function MapView({ day, layers }: { day: DayData | null; layers: Layers }) {
  const [style, setStyle] = useState<string | StyleSpecification>(BASEMAP);
  const [loaded, setLoaded] = useState(false);

  const deckLayers = useMemo(() => {
    if (!day) return [];
    const cells = day.risk.features;
    const high = cells.filter((c) => c.properties.risk_class === "high");
    const units = day.decisions?.features ?? [];
    const moved = units.filter((u) => u.properties.cell_id);
    return [
      new GeoJsonLayer<CellProps>({
        id: "cells",
        data: day.risk as never,
        visible: layers.risk,
        filled: true,
        stroked: true,
        getFillColor: (f) => FILL[f.properties.risk_class],
        getLineColor: [255, 255, 255, 220],
        lineWidthUnits: "pixels",
        getLineWidth: 1,
        pickable: true,
        autoHighlight: true,
        highlightColor: [29, 38, 48, 60],
        updateTriggers: { getFillColor: day.risk.date },
        transitions: { getFillColor: ms(350) },
      }),
      new TextLayer<Cell>({
        id: "ranks",
        data: high,
        visible: layers.risk,
        // top-left corner of the cell, so fires and patrols at the centre never hide the rank
        getPosition: (c) => [c.properties.lon - 0.085, c.properties.lat + 0.075],
        getText: (c) => String(c.properties.rank),
        getSize: 17 * S,
        fontFamily: "Public Sans Variable, system-ui",
        fontWeight: 700,
        getColor: [255, 255, 255, 255],
        outlineWidth: 2,
        outlineColor: [150, 25, 15, 255],
        fontSettings: { sdf: true },
        characterSet: "0123456789",
      }),
      // under the patrols and fires: the four patrol regions named in the panel
      new TextLayer<Region>({
        id: "regions",
        data: REGIONS,
        visible: WIDE,
        getPosition: (r) => r.pos,
        getText: (r) => r.name,
        getTextAnchor: (r) => r.anchor,
        getSize: 15 * S,
        fontFamily: "Public Sans Variable, system-ui",
        fontWeight: 700,
        getColor: [29, 38, 48, 255],
        background: true,
        getBackgroundColor: [255, 255, 255, 235],
        backgroundPadding: [5 * S, 2 * S],
        characterSet: "auto",
      }),
      new LineLayer<Unit>({
        id: "moves",
        data: moved,
        visible: layers.patrols,
        getSourcePosition: (u) => u.properties.base,
        getTargetPosition: (u) => beside(u.geometry.coordinates),
        getColor: [31, 58, 95, 150],
        getWidth: 2,
        widthUnits: "pixels",
        transitions: { getTargetPosition: ms(700) },
      }),
      new ScatterplotLayer<Unit>({
        id: "bases",
        data: units,
        visible: layers.patrols,
        getPosition: (u) => u.properties.base,
        getRadius: 4 * S,
        radiusUnits: "pixels",
        stroked: true,
        filled: true,
        getFillColor: [255, 255, 255, 255],
        getLineColor: [31, 58, 95, 255],
        lineWidthUnits: "pixels",
        getLineWidth: 2,
      }),
      new ScatterplotLayer<Unit>({
        id: "units",
        data: units,
        visible: layers.patrols,
        getPosition: (u) => (u.properties.cell_id ? beside(u.geometry.coordinates) : u.geometry.coordinates),
        getRadius: 7 * S,
        radiusUnits: "pixels",
        stroked: true,
        getFillColor: [31, 58, 95, 255],
        getLineColor: [255, 255, 255, 255],
        lineWidthUnits: "pixels",
        getLineWidth: 2,
        pickable: true,
        transitions: { getPosition: { duration: ms(700), easing: (t: number) => 1 - Math.pow(1 - t, 3) } },
      }),
      new ScatterplotLayer<Fire>({
        id: "fires",
        data: day.fires.features,
        visible: layers.fires,
        getPosition: (f) => f.geometry.coordinates,
        getRadius: (f) => (7 + Math.min(5, f.properties.n_det / 4)) * S,
        radiusUnits: "pixels",
        stroked: true,
        getFillColor: [177, 0, 38, 255],
        getLineColor: [255, 255, 255, 255],
        lineWidthUnits: "pixels",
        getLineWidth: 2.5,
        pickable: true,
        updateTriggers: { getRadius: day.fires.date },
        transitions: { getRadius: { duration: ms(450), enter: () => [0], easing: (t: number) => 1 - Math.pow(1 - t, 4) } },
      }),
    ];
  }, [day, layers]);

  return (
    <Map
      initialViewState={{ bounds: [8.1, 34.85, 11.15, 37.42], fitBoundsOptions: { padding: { top: 120, bottom: 150, left: 90, right: 40 } } }}
      minZoom={6}
      maxZoom={11}
      mapStyle={style}
      onLoad={(e) => {
        setLoaded(true);
        const map = e.target;
        for (const id of HIDDEN_LABELS) if (map.getLayer(id)) map.setLayoutProperty(id, "visibility", "none");
        // city labels inside the four patrol regions (Bizerte, Béja, Al-Kef, Jendouba) give way to our region names;
        // Tunis, Sousse and the Algerian towns stay as landmarks
        for (const l of map.getStyle().layers) {
          if (l.type !== "symbol" || !/^place_(city|capital)/.test(l.id)) continue;
          const off: unknown = ["!", ["within", REGION_BOX]];
          map.setFilter(l.id, (l.filter ? ["all", l.filter, off] : off) as never);
        }
      }}
      onError={() => !loaded && setStyle(PLAIN)} // basemap unreachable (offline): keep the grid on a plain ground
      attributionControl={{ compact: true }}
      style={{ position: "absolute", inset: 0 }}
    >
      <NavigationControl position="top-right" showCompass={false} />
      <DeckOverlay layers={deckLayers} getTooltip={tooltip} />
    </Map>
  );
}
