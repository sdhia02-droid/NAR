// Copy of the deck generator (S12). Needs: npm i pptxgenjs, and apply_theme.js (path in APPLY_THEME_JS).
// Talk:    node build_deck.js signal presentation/NAR_presentation.pptx main     (ends on Merci)
// Annexes: node build_deck.js signal presentation/NAR_annexes.pptx annexes    (variants: braise, carte)
// NAR - final deck (S12). One storyline, three visual themes to compare.
// usage: node build_v2.js <braise|carte|signal> <out.pptx>
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.APPLY_THEME_JS || "./apply_theme.js");

const VARIANT = process.argv[2] || "carte";
const OUT = process.argv[3] || `variants/NAR_${VARIANT}.pptx`;
const PART = process.argv[4] || "main"; // main = the talk, ends on "Merci" · annexes = backup slides for questions
const FIG = "D:/NAR/presentation/";
const CAP = "D:/NAR/presentation/captures/";

// ---------- themes ----------
// Every theme keeps the dashboard's own signal colours (fire red, amber, low-risk green, patrol navy),
// so the screenshots and the slides speak the same language.
const THEMES = {
  // Embers: dark charcoal, fire glowing on it. Dramatic, the screenshots read as lit screens.
  braise: {
    head: "Bahnschrift SemiBold", body: "Segoe UI", headBold: false,
    bg: "16120F", panel: "231D18", ink: "F5EFE6", muted: "B3A79A", rule: "3A3029", th: "4A3B30",
    fire: "F0533A", amber: "F2A541", low: "8DB580", patrol: "4A78B5", paper: "F6F1E8",
    dark: "0E0B09", darkInk: "F5EFE6", darkMuted: "B3A79A",
    chartInk: "F5EFE6", baseline: "8C8178",
  },
  // Field map: warm paper, ink navy, fire red. The dashboard's own world, printed.
  carte: {
    head: "Georgia", body: "Segoe UI", headBold: true,
    bg: "FAF7F0", panel: "F0EADD", ink: "1D2733", muted: "5E6670", rule: "DCD3C2", th: "1F3A5F",
    fire: "C8102E", amber: "E39B2D", low: "9DBF8A", patrol: "1F3A5F", paper: "FFFFFF",
    dark: "1D2733", darkInk: "FAF7F0", darkMuted: "B9C0C8",
    chartInk: "1D2733", baseline: "9AA1A9",
  },
  // Signal: civil-protection signage. White, navy band, red and orange signal stripes.
  signal: {
    head: "Bahnschrift SemiBold", body: "Segoe UI", headBold: false,
    bg: "FFFFFF", panel: "EEF2F6", ink: "0F1B2D", muted: "4F5B6B", rule: "D5DCE4", th: "0F2A4A",
    fire: "D62828", amber: "F28C28", low: "8FBF7F", patrol: "0F2A4A", paper: "FFFFFF",
    dark: "0F2A4A", darkInk: "FFFFFF", darkMuted: "AFC0D4",
    chartInk: "0F1B2D", baseline: "9AA5B1",
  },
};
const P = THEMES[VARIANT];
if (!P) throw new Error("unknown variant " + VARIANT);

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5 in
pres.theme = { headFontFace: P.head, bodyFontFace: P.body };
pres.title = "NAR - Où le feu risque-t-il de prendre demain ?";
pres.author = "Équipe NAR";
pres.subject = "ISIMA Mahdia, Licence 3";

const W = 13.333, H = 7.5, M = 0.6;

// ---------- masters ----------
const footer = "NAR · risque d'incendie et patrouilles · Nord de la Tunisie";
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: P.bg },
  objects: [
    ...(VARIANT === "signal" ? [{ rect: { x: 0, y: 0, w: 0.18, h: H, fill: { color: P.patrol } } }] : []),
    { text: { text: footer, options: { x: M, y: 7.02, w: 8, h: 0.28, fontFace: P.body, fontSize: 10, color: P.muted, margin: 0 } } },
  ],
  slideNumber: { x: 12.23, y: 7.02, w: 0.5, h: 0.28, fontFace: P.body, fontSize: 10, color: P.muted, align: "right" },
});
pres.defineSlideMaster({ title: "DARK", background: { color: P.dark }, objects: [] });

// ---------- helpers ----------
const T = (s, text, o) => s.addText(text, { isTextBox: true, margin: 0, fontFace: P.body, color: P.ink, ...o });
// the signature: the dashboard's risk scale, three squares low -> moderate -> high
function scale(s, x, y, sz = 0.16) {
  [P.low, P.amber, P.fire].forEach((c, i) => s.addShape(pres.shapes.RECTANGLE, { x: x + i * (sz + 0.05), y, w: sz, h: sz, fill: { color: c }, line: { color: c, width: 0 }, objectName: "échelle de risque " + (i + 1) }));
}
function title(s, text, kicker) {
  scale(s, M, 0.42);
  if (kicker) T(s, kicker.toUpperCase(), { x: M + 0.75, y: 0.36, w: 9, h: 0.28, fontSize: 11, bold: true, color: P.muted, charSpacing: 2, valign: "middle" });
  T(s, text, { x: M, y: 0.72, w: W - 2 * M, h: 0.8, fontFace: P.head, bold: P.headBold, fontSize: 30, color: P.ink, valign: "middle", objectName: "titre" });
}
function rank(s, n, x, y, fill = P.fire, size = 0.46, fs = 15) {
  s.addText(String(n), { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.07, x, y, w: size, h: size, fill: { color: fill }, line: { color: fill, width: 0 }, color: "FFFFFF",
    fontFace: P.body, fontSize: fs, bold: true, align: "center", valign: "middle", margin: 0, objectName: "repère " + n });
}
function panel(s, x, y, w, h, name, color = P.panel) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color }, line: { color, width: 0 }, objectName: name });
}
// a screenshot on a light "screen" with a hairline, readable on every background
function screen(s, path, x, y, w, h, alt) {
  s.addShape(pres.shapes.RECTANGLE, { x: x - 0.06, y: y - 0.06, w: w + 0.12, h: h + 0.12, fill: { color: P.paper }, line: { color: P.rule, width: 0.75 }, objectName: "cadre " + alt });
  s.addImage({ path, x, y, w, h, altText: alt });
}
function stat(s, big, label, x, y, w, color = P.fire, bigSize = 40) {
  T(s, big, { x, y, w, h: 0.75, fontFace: P.head, bold: P.headBold, fontSize: bigSize, color, valign: "bottom" });
  T(s, label, { x, y: y + 0.8, w, h: 0.9, fontSize: 14, color: P.muted, valign: "top" });
}
const content = () => pres.addSlide({ masterName: "CONTENT" });
const chartBase = {
  titleColor: P.chartInk, titleFontFace: P.body, titleFontSize: 13,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 13, dataLabelColor: P.chartInk, dataLabelFontFace: P.body, dataLabelFontBold: true,
  catAxisLabelColor: P.chartInk, catAxisLabelFontSize: 12, catAxisLabelFontFace: P.body, catAxisLineShow: true, catAxisLineColor: P.rule,
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  legendFontSize: 12, legendFontFace: P.body, legendColor: P.chartInk,
};

// =========================================================== MAIN STORY (≈ 6 min 30)
let s;
if (PART === "main") {
// ---------- 1. title ----------
s = pres.addSlide({ masterName: "DARK" });
scale(s, M, 0.7, 0.22);
T(s, "NAR", { x: M, y: 1.25, w: 6, h: 1.3, fontFace: P.head, bold: P.headBold, fontSize: 80, color: P.darkInk, valign: "bottom" });
T(s, "Où le feu risque-t-il de prendre demain ?", { x: M, y: 2.7, w: 5.6, h: 1.2, fontFace: P.head, bold: P.headBold, fontSize: 28, color: P.darkInk, valign: "top" });
T(s, "Prévision du risque d'incendie et patrouilles pilotées par des agents, sur cinq ans de données réelles (2020–2024), Nord de la Tunisie.", { x: M, y: 4.0, w: 5.4, h: 1.1, fontSize: 16, color: P.darkMuted, valign: "top" });
T(s, "ISIMA Mahdia · Licence 3", { x: M, y: 6.55, w: 5.5, h: 0.35, fontSize: 13, color: P.darkMuted });
screen(s, CAP + "d_0725_full.png", 6.55, 1.55, 6.2, 3.4875, "Tableau de bord NAR, 25 juillet 2023");
T(s, "Le tableau de bord NAR, 25 juillet 2023 : risque prévu la veille, feux réels, patrouilles", { x: 6.55, y: 5.2, w: 6.2, h: 0.5, fontSize: 12, color: P.darkMuted, valign: "top" });
s.addNotes("20 s. Bonjour. Chaque été, la protection civile se pose la même question : où le feu risque-t-il de prendre demain, et où placer nos patrouilles ? NAR y répond de bout en bout : des données satellite brutes jusqu'à ce tableau de bord, sur cinq ans de données réelles.");

// ---------- 2. problem ----------
s = content();
title(s, "Chaque été, le nord brûle, et les patrouilles sont comptées", "Le problème");
panel(s, M, 1.65, 5.3, 5.2, "fond carte", P.paper);
s.addImage({ path: FIG + "fig_carte_feux_fr.png", x: M + 0.2, y: 1.75, w: 4.9, h: 5.0, sizing: { type: "contain", w: 4.9, h: 5.0 }, altText: "Jours de feu par cellule 2020-2024, les 4 régions de patrouille entourées" });
stat(s, "25 727", "détections de feu par satellite (VIIRS), 2020–2024, sur 98 cellules de 25 km", 6.3, 1.6, 2.05, P.fire, 34);
stat(s, "64 %", "des jours de feu tombent entre juin et septembre", 8.5, 1.6, 2.05, P.amber, 34);
stat(s, "13", "patrouilles pour 4 gouvernorats, qui concentrent 54 % des feux", 10.7, 1.6, 2.05, P.patrol, 34);
s.addChart(pres.charts.BAR, [{ name: "Part des jours de feu", labels: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
  values: [2.8, 2.7, 2.8, 2.3, 3.6, 8.2, 16.6, 21.4, 17.7, 14.6, 5.1, 2.1] }], {
  ...chartBase, x: 6.3, y: 3.75, w: 6.45, h: 3.05, barDir: "col", barGapWidthPct: 35,
  chartColors: [P.baseline, P.baseline, P.baseline, P.baseline, P.baseline, P.fire, P.fire, P.fire, P.fire, P.baseline, P.baseline, P.baseline],
  showTitle: true, title: "Part des jours de feu par mois, 2020–2024 (%)", dataLabelFormatCode: "0", dataLabelFontSize: 11, valAxisMaxVal: 25, showLegend: false,
});
s.addNotes("30 s. Chaque carré de la carte fait 0,25 degré, environ 25 km. Plus il est rouge, plus il a brûlé entre 2020 et 2024 : 25 727 détections satellite. Deux tiers des jours de feu tombent l'été, de juin à septembre. Les quatre gouvernorats entourés, Bizerte, Béja, Jendouba et Le Kef, concentrent plus de la moitié des feux, avec 13 patrouilles. On ne peut pas être partout : il faut choisir chaque matin.");

// ---------- 3. what is different ----------
s = content();
title(s, "Ce qui rend NAR différent", "Notre approche");
const diffs = [
  ["Données réelles, de bout en bout", "4,3 millions de relevés météo horaires et chaque détection satellite, reconstruits depuis des sources ouvertes."],
  ["Aucune fuite du futur", "Test automatique : on efface demain et rien ne change. Il attrape aussi une fuite d'un jour introduite exprès."],
  ["Règle de succès fixée avant le test", "Le critère de l'été 2023 a été écrit avant de voir les résultats. Nous le rapportons, même quand il échoue."],
  ["De la prévision à la décision", "Des agents négocient chaque jour où envoyer les patrouilles ; chaque message est stocké et explicable."],
];
diffs.forEach(([h, b], i) => {
  const x = M + (i % 2) * 6.15, y = 1.75 + Math.floor(i / 2) * 2.55;
  panel(s, x, y, 5.95, 2.3, "point " + (i + 1));
  rank(s, i + 1, x + 0.3, y + 0.32, i === 3 ? P.patrol : P.fire);
  T(s, h, { x: x + 0.98, y: y + 0.3, w: 4.75, h: 0.5, fontFace: P.head, bold: P.headBold, fontSize: 19, valign: "middle" });
  T(s, b, { x: x + 0.98, y: y + 0.92, w: 4.75, h: 1.2, fontSize: 15, color: P.muted, valign: "top" });
});
s.addNotes("30 s. Quatre choses nous distinguent. Les données sont réelles. Un modèle de risque peut tricher en regardant demain sans le vouloir : nous avons un test qui efface le futur, et il détecte une fuite volontaire. Nous avons fixé la règle de succès avant de voir l'été 2023. Et on ne s'arrête pas à une carte : des agents décident où placer les patrouilles.");

// ---------- 4. architecture ----------
s = content();
title(s, "Une technologie, un rôle", "Architecture");
const steps = [
  ["HDFS", "stocke l'historique brut", "3 nœuds · réplication 2"],
  ["MapReduce", "nettoie et agrège par jour", "4,3 M heures → 179 k jours"],
  ["Spark", "construit les variables", "170 226 lignes, sans fuite"],
  ["LightGBM", "prédit le risque du lendemain", "1 probabilité par cellule"],
  ["MongoDB", "sert la carte du jour", "requête en 3 ms"],
  ["Redis Streams", "transporte les messages des agents", "Contract-Net, 4 régions"],
  ["FastAPI", "une seule porte d'entrée", "11 routes · p95 < 60 ms"],
  ["React + MapLibre", "le tableau de bord", "rejoue un été jour par jour"],
];
T(s, "TRAITEMENT PAR LOTS", { x: M, y: 1.62, w: 6, h: 0.3, fontSize: 11, bold: true, color: P.fire, charSpacing: 2 });
T(s, "SERVICE ET DÉCISION", { x: M, y: 4.22, w: 6, h: 0.3, fontSize: 11, bold: true, color: P.patrol, charSpacing: 2 });
steps.forEach(([tech, job, num], i) => {
  const col = i % 4, row = Math.floor(i / 4);
  const x = M + col * 3.1, y = 1.98 + row * 2.6;
  panel(s, x, y, 2.75, 2.05, tech);
  rank(s, i + 1, x + 0.22, y + 0.22, row === 0 ? P.fire : P.patrol, 0.42, 14);
  T(s, tech, { x: x + 0.78, y: y + 0.2, w: 1.9, h: 0.46, fontFace: P.head, bold: P.headBold, fontSize: 17, valign: "middle" });
  T(s, job, { x: x + 0.22, y: y + 0.8, w: 2.35, h: 0.6, fontSize: 14, color: P.ink, valign: "top" });
  T(s, num, { x: x + 0.22, y: y + 1.45, w: 2.4, h: 0.4, fontSize: 13, bold: true, color: row === 0 ? P.fire : P.patrol, valign: "top" });
  if (col < 3) s.addShape(pres.shapes.LINE, { x: x + 2.77, y: y + 1.02, w: 0.31, h: 0, line: { color: P.muted, width: 1.25, endArrowType: "triangle" }, objectName: "flèche " + (i + 1) });
});
T(s, "Tout tourne en Docker sur ce portable, démarré par une seule commande et vérifié par un test de fumée en 70 s.", { x: M, y: 6.6, w: 12.1, h: 0.32, fontSize: 13, color: P.muted, italic: true });
s.addNotes("40 s. Chaque technologie a un seul rôle. En haut, le traitement par lots : HDFS garde l'historique sur trois nœuds, MapReduce transforme 4,3 millions d'heures en 179 000 jours et retire les torchères industrielles, Spark construit 170 000 lignes de variables sans fuite, LightGBM prédit le risque du lendemain. En bas, le service : MongoDB rend la carte du jour en 3 millisecondes, Redis transporte les messages des agents, FastAPI expose le tout et React l'affiche. Une commande démarre tout.");

// ---------- 5. demo ----------
s = content();
title(s, "Démo : le 25 juillet 2023, vu par NAR la veille", "Démo en direct");
const ix = M, iy = 1.7, iw = 8.9, k = iw / 1920, ih = 1080 * k;
screen(s, CAP + "d_0725_full.png", ix, iy, iw, ih, "Tableau de bord NAR le 25 juillet 2023");
const marks = [ // [n, px, py] on the 1920x1080 capture
  [1, 412, 222], [2, 628, 395], [3, 1385, 262], [4, 880, 128], [5, 345, 942],
];
marks.forEach(([n, px, py]) => rank(s, n, ix + px * k - 0.03, iy + py * k - 0.03, P.patrol, 0.36, 12));
const tour = [
  ["Le risque prévu la veille", "rouge : les 10 % de cellules les plus à risque, classées"],
  ["Les feux réels du jour", "13 feux, dont 5 dans une cellule rouge"],
  ["Le pourquoi", "« a brûlé cette semaine · 39 jours sans pluie »"],
  ["Les patrouilles des agents", "reliées à leur base ; vérificateur : 8/8 cellules couvertes"],
  ["Rejouer l'été", "un jour toutes les 0,9 s : le risque suit la sécheresse"],
];
tour.forEach(([h, b], i) => {
  const y = 1.7 + i * 1.0;
  rank(s, i + 1, 9.85, y + 0.02, P.patrol, 0.36, 12);
  T(s, h, { x: 10.35, y, w: 2.4, h: 0.36, fontSize: 14, bold: true, valign: "middle" });
  T(s, b, { x: 10.35, y: y + 0.38, w: 2.4, h: 0.58, fontSize: 12, color: P.muted, valign: "top" });
});
s.addNotes("1 min 30, DÉMO EN DIRECT : passer au navigateur (Alt+Tab), suivre presentation/demo_script.md. Si le direct échoue, rester sur cette diapositive et la commenter repère par repère, ou lancer presentation/demo_backup.mp4. 1) La carte s'ouvre sur le 25 juillet 2023 : les cellules rouges sont les 10 % les plus à risque, prévues la veille. 2) Les feux réels de ce jour tombent dans ces cellules : 5 des 13 feux. 3) Le panneau explique pourquoi : a brûlé cette semaine, 39 jours sans pluie. 4) Les patrouilles, en bleu, ont été placées par les agents ; le vérificateur confirme 8 cellules à risque élevé sur 8 couvertes. 5) Revenir au 2 juin (touche Début) et lancer la rediffusion 30 s, puis revenir aux diapositives.");

// ---------- 6. model results ----------
s = content();
title(s, "Le modèle repère plus de feux que la carte historique", "Résultat 1 · la prévision");
s.addChart(pres.charts.BAR, [
  { name: "Tous les feux", labels: ["NAR (LightGBM)", "Carte historique des feux", "Indice chaud-sec-venté"], values: [41.8, 35.3, 8.0] },
  { name: "Nouveaux départs", labels: ["NAR (LightGBM)", "Carte historique des feux", "Indice chaud-sec-venté"], values: [34.2, 28.1, 9.9] },
], {
  ...chartBase, x: M, y: 1.7, w: 7.5, h: 5.1, barDir: "col", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [P.fire, P.baseline],
  showTitle: true, title: "Feux du lendemain dans les 10 % de cellules désignées (%)", dataLabelFormatCode: "0", valAxisMaxVal: 50, showLegend: true, legendPos: "b",
});
stat(s, "42 %", "des feux du lendemain tombent dans les 10 % de cellules que NAR désigne, contre 35 % avec la carte historique", 8.6, 1.7, 4.15, P.fire, 44);
panel(s, 8.6, 4.15, 4.15, 2.65, "test honnête");
T(s, [
  { text: "Un test honnête", options: { bold: true, fontFace: P.head, fontSize: 17, breakLine: true } },
  { text: "Entraîné sur 2020–2022, jugé sur juin 2023 → déc. 2024 : 933 feux jamais vus.", options: { breakLine: true } },
  { text: "Une régression logistique fait presque aussi bien : le gain vient des variables (feux récents, sécheresse), pas de l'algorithme." },
], { x: 8.85, y: 4.35, w: 3.7, h: 2.35, fontSize: 14, color: P.ink, valign: "top", paraSpaceAfter: 5 });
s.addNotes("40 s. Imaginons que la protection civile ne surveille chaque jour que les 10 % de cellules les plus risquées. Avec NAR, elle couvre 42 % des feux du lendemain, contre 35 % avec la carte historique des feux, et 8 % avec un simple indice chaud-sec-venté. Même pour les nouveaux départs, qui n'ont pas brûlé la semaine d'avant, on passe de 28 à 34 %. Le test porte sur 18 mois jamais vus. Et soyons honnêtes : une régression logistique fait presque aussi bien ; ce sont les variables qui portent le résultat.");

// ---------- 7. agents ----------
s = content();
title(s, "Les agents se répartissent les patrouilles chaque jour", "De la prévision à la décision");
const flow = [
  ["Qualité des données", "vérifie la prévision du jour"],
  ["Prévisionniste", "envoie à chaque région le risque de ses cellules"],
  ["4 agents régionaux", "placent leurs patrouilles ; s'il en manque, ils en empruntent (Contract-Net)"],
  ["Vérificateur", "contrôle les 4 plans et compte les cellules couvertes"],
];
flow.forEach(([h, b], i) => {
  const y = 1.75 + i * 1.28;
  panel(s, M, y, 5.0, 1.08, h);
  rank(s, i + 1, M + 0.22, y + 0.3, i === 2 ? P.fire : P.patrol, 0.46);
  T(s, h, { x: M + 0.85, y: y + 0.12, w: 4.0, h: 0.4, fontFace: P.head, bold: P.headBold, fontSize: 16, valign: "middle" });
  T(s, b, { x: M + 0.85, y: y + 0.52, w: 4.0, h: 0.5, fontSize: 12.5, color: P.muted, valign: "top" });
  if (i < 3) s.addShape(pres.shapes.LINE, { x: M + 0.45, y: y + 1.09, w: 0, h: 0.18, line: { color: P.muted, width: 1.25, endArrowType: "triangle" }, objectName: "flèche agents " + (i + 1) });
});
screen(s, CAP + "c_0901_map.png", 6.05, 1.75, 4.2, 3.258, "Patrouilles du 1er septembre 2023 reliées à leurs bases");
screen(s, CAP + "c_0901_agents.png", 6.05, 5.25, 3.25, 1.383, "Panneau des agents : prêt d'une patrouille de Béja à Bizerte");
T(s, [
  { text: "1er septembre 2023", options: { bold: true, breakLine: true } },
  { text: "Bizerte manque d'unités : Béja lui prête P-BÉJA-2 (59 km). 5 feux ce jour, les 5 dans des cellules à risque élevé.", options: {} },
], { x: 10.5, y: 1.75, w: 2.25, h: 3.2, fontSize: 13, color: P.ink, valign: "top", paraSpaceAfter: 4 });
stat(s, "83", "négociations Contract-Net sur l'été 2023, chaque message stocké", 9.6, 5.1, 3.15, P.patrol, 34);
s.addNotes("30 s. Les patrouilles ne sont pas placées à la main. Sept agents, chacun dans son processus, communiquent par Redis : la qualité des données, le prévisionniste, quatre agents régionaux et un vérificateur. Quand une région a plus de cellules rouges que d'unités, elle lance un appel d'offres aux autres : c'est le protocole Contract-Net. Ici le 1er septembre, Béja prête une unité à Bizerte. 83 négociations sur l'été, toutes rejouables.");

// ---------- 8. patrol backtest ----------
s = content();
title(s, "Les patrouilles : nettement mieux que des bases fixes", "Résultat 2 · la décision, été 2023");
s.addChart(pres.charts.BAR, [
  { name: "Feux avec une patrouille à moins de 20 km (%)", labels: ["NAR prévention", "NAR", "Agents + carte historique", "Bases fixes"], values: [44.4, 65.2, 59.3, 46.7] },
], {
  ...chartBase, x: M, y: 1.7, w: 7.3, h: 5.1, barDir: "bar", barGapWidthPct: 40, chartColors: [P.patrol, P.fire, P.amber, P.baseline],
  catAxisLabelFontSize: 14, dataLabelFontSize: 16,
  showTitle: true, title: "135 feux, mêmes 13 patrouilles : % à moins de 20 km d'une patrouille", dataLabelFormatCode: "0\" %\"", valAxisMaxVal: 80, showLegend: false,
});
const verdicts = [
  ["+19 pts", "face aux bases fixes", "prouvé : intervalle à 95 % de +8 à +28", P.fire],
  ["+6 pts", "face aux agents guidés par la carte historique", "non prouvé : intervalle de −3 à +15", P.amber],
  ["0 pt", "prévention des nouveaux départs", "non prouvé : notre règle fixée d'avance n'est pas remplie", P.muted],
];
verdicts.forEach(([big, what, why, col], i) => {
  const y = 1.7 + i * 1.73;
  panel(s, 8.4, y, 4.35, 1.55, "verdict " + (i + 1));
  T(s, big, { x: 8.62, y: y + 0.14, w: 1.55, h: 0.62, fontFace: P.head, bold: P.headBold, fontSize: 26, color: col, valign: "middle" });
  T(s, what, { x: 10.2, y: y + 0.14, w: 2.4, h: 0.66, fontSize: 13.5, bold: true, valign: "middle" });
  T(s, why, { x: 8.62, y: y + 0.88, w: 3.95, h: 0.55, fontSize: 13, color: P.muted, valign: "top" });
});
s.addNotes("50 s. Nous avons rejoué l'été 2023 jour par jour avec les mêmes 13 patrouilles. Bases fixes : 47 % des feux ont une patrouille à moins de 20 km. Avec NAR : 65 %, 19 points de plus, et l'intervalle de confiance est entièrement positif. Face à des agents guidés seulement par la carte historique, on gagne 6 points, mais l'intervalle contient zéro : ce n'est pas prouvé sur un seul été de 135 feux. Et le mode prévention, pensé pour les nouveaux départs, ne fait pas mieux. Nous avions fixé la règle avant de voir 2023 : elle n'est pas remplie, et nous le disons.");

// ---------- 9. limits ----------
s = content();
title(s, "Nos limites, dites franchement", "Limites");
const limits = [
  ["Le satellite ne voit pas tout", "VIIRS passe deux fois par jour à 375 m : les petits feux vite éteints manquent, et une détection n'est pas un départ de feu."],
  ["Les patrouilles sont simulées", "Bases, unités et rayon de 20 km sont des hypothèses : nous mesurons la couverture, pas des feux évités."],
  ["Un seul été pour juger les agents", "135 feux : les intervalles restent larges, d'où un gain non prouvé face à la carte historique."],
  ["Il manque des variables", "Végétation, relief, routes, population : le modèle ne voit que la météo et l'historique des feux."],
];
limits.forEach(([h, b], i) => {
  const x = M + (i % 2) * 6.15, y = 1.75 + Math.floor(i / 2) * 2.55;
  panel(s, x, y, 5.95, 2.3, "limite " + (i + 1));
  rank(s, i + 1, x + 0.3, y + 0.32, P.muted);
  T(s, h, { x: x + 0.98, y: y + 0.3, w: 4.75, h: 0.5, fontFace: P.head, bold: P.headBold, fontSize: 19, valign: "middle" });
  T(s, b, { x: x + 0.98, y: y + 0.92, w: 4.75, h: 1.2, fontSize: 15, color: P.muted, valign: "top" });
});
s.addNotes("25 s. Quatre limites. Le satellite rate les petits feux. Les patrouilles sont simulées : nous mesurons la couverture, pas des feux évités. Un seul été de test laisse des intervalles larges. Et le modèle ne voit ni la végétation ni le relief.");

// ---------- 10. next ----------
s = content();
title(s, "Et ensuite", "Suite");
const next = [
  ["Tout le Maghreb", "Grille de 0,1°, 2012–2024, environ 40 Go : HDFS + Spark sont déjà faits pour ce volume."],
  ["Voir le terrain", "Ajouter la végétation (NDVI), l'occupation du sol, la pente, les routes et la population."],
  ["Après le départ du feu", "Prévoir l'escalade d'un feu actif, puis le risque d'inondation sur les pentes brûlées."],
];
next.forEach(([h, b], i) => {
  const x = M + i * 4.1;
  panel(s, x, 1.75, 3.85, 3.6, "suite " + (i + 1));
  rank(s, i + 1, x + 0.3, 2.05, P.patrol);
  T(s, h, { x: x + 0.3, y: 2.8, w: 3.25, h: 0.6, fontFace: P.head, bold: P.headBold, fontSize: 21, valign: "top" });
  T(s, b, { x: x + 0.3, y: 3.5, w: 3.25, h: 1.7, fontSize: 15, color: P.muted, valign: "top" });
});
T(s, "Et une allocation optimale des patrouilles (couverture maximale) pour remplacer les règles des agents.", { x: M, y: 5.75, w: 12.1, h: 0.4, fontSize: 15, color: P.muted, italic: true });
s.addNotes("20 s. La suite : passer au Maghreb entier, ajouter le terrain, et suivre le feu après son départ, jusqu'au risque d'inondation sur les pentes brûlées.");

// ---------- 11. close ----------
s = pres.addSlide({ masterName: "DARK" });
scale(s, M, 0.7, 0.22);
T(s, "Merci", { x: M, y: 1.1, w: 6, h: 1.2, fontFace: P.head, bold: P.headBold, fontSize: 66, color: P.darkInk, valign: "bottom" });
T(s, "Questions ?", { x: M, y: 2.35, w: 6, h: 0.7, fontFace: P.head, bold: P.headBold, fontSize: 28, color: P.darkInk });
const recap = [["42 %", "des feux du lendemain repérés dans 10 % des cellules", P.fire], ["+19 pts", "de couverture face aux bases fixes, prouvé", P.amber], ["933", "feux jamais vus pour juger le modèle, règle fixée d'avance", P.darkInk]];
recap.forEach(([b, l, c], i) => {
  T(s, b, { x: M, y: 3.45 + i * 0.95, w: 1.9, h: 0.7, fontFace: P.head, bold: P.headBold, fontSize: 30, color: c, valign: "middle" });
  T(s, l, { x: M + 2.0, y: 3.45 + i * 0.95, w: 4.0, h: 0.7, fontSize: 15, color: P.darkMuted, valign: "middle" });
});
T(s, "Méthode, preuves et décisions : docs/ · tout se relance avec scripts\\start.ps1 · données : Open-Meteo (ERA5), NASA FIRMS VIIRS, geoBoundaries", { x: M, y: 6.55, w: 12.1, h: 0.4, fontSize: 12, color: P.darkMuted });
screen(s, CAP + "d_0901_full.png", 6.95, 1.2, 5.8, 3.2625, "Tableau de bord NAR, 1er septembre 2023");
s.addNotes("10 s. Merci. En résumé : 42 % des feux du lendemain repérés dans 10 % des cellules, 19 points de couverture en plus face aux bases fixes, et une évaluation honnête. Nous sommes prêts pour vos questions. Fin de la présentation. Si une question demande plus de détail : ouvrir presentation/NAR_annexes.pptx ; réponses préparées dans presentation/jury_QA.md.");
}

// =========================================================== ANNEXES (questions du jury)
if (PART === "annexes") {
function annex(t, kicker) { const a = content(); title(a, t, "Annexe · " + kicker); return a; }

// A1. data pipeline numbers
s = annex("Des données brutes aux variables : les chiffres", "données");
const rows = [
  ["Étape", "Entrée", "Sortie", "Preuve"],
  ["Collecte (S01)", "Open-Meteo ERA5, FIRMS VIIRS", "98 cellules × chaque heure 2020–2024 ; 25 727 détections", "docs/steps/S01-data.md"],
  ["HDFS (S02)", "fichiers bruts", "5 années, réplication 2, 2 DataNodes, état HEALTHY", "fsck, capture ci-contre"],
  ["MapReduce (S03)", "4 297 104 heures", "179 051 jours-cellules ; combineur : 408,7 → 27,3 Mo, 92 → 59 s", "= pandas sur juillet 2023"],
  ["Spark (S04)", "jours + feux", "170 226 lignes, 3 412 positifs (2,0 %)", "test de fuite PASS"],
  ["MongoDB (S06)", "prédictions finales", "56 742 cartes jour-cellule, requête du jour en 2,7 ms", "docs/evidence/S06"],
];
s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? "FFFFFF" : P.ink, fill: { color: i === 0 ? P.th : (i % 2 ? P.panel : P.bg) } } }))), {
  x: M, y: 1.75, w: 8.1, colW: [1.6, 1.9, 3.0, 1.6], fontFace: P.body, fontSize: 12, border: { type: "solid", pt: 0.5, color: P.rule }, valign: "middle", margin: 0.06, rowH: 0.62,
});
screen(s, CAP + "c_hdfs_nar.png", 9.05, 1.75, 3.7, 1.286, "Explorateur HDFS : dossiers /nar");
T(s, "Le lac de données /nar dans HDFS : raw, clean, features, models, outputs, ref", { x: 9.05, y: 3.2, w: 3.7, h: 0.6, fontSize: 12, color: P.muted, valign: "top" });
s.addNotes("Annexe. Si le jury demande le volume ou pourquoi MapReduce : le combineur réduit le trafic réseau de 93 % ; résultat identique à pandas.");

// A2. leakage test
s = annex("Le test de fuite : on efface demain, rien ne doit changer", "méthode");
const leak = [
  ["Couper", "On recalcule toutes les variables avec les données arrêtées au 20 juillet 2023."],
  ["Comparer", "Chaque ligne jusqu'au 20 juillet doit être identique au calcul complet."],
  ["Piéger", "On introduit exprès une fuite d'un jour : le test doit échouer, et il échoue (98 lignes changent)."],
  ["Relire", "300 lignes vérifiées à la main contre les données brutes."],
];
leak.forEach(([h, b], i) => {
  const x = M + i * 3.1;
  panel(s, x, 1.85, 2.85, 3.3, h);
  rank(s, i + 1, x + 0.25, 2.1, i === 2 ? P.fire : P.patrol);
  T(s, h, { x: x + 0.25, y: 2.75, w: 2.4, h: 0.5, fontFace: P.head, bold: P.headBold, fontSize: 19 });
  T(s, b, { x: x + 0.25, y: 3.3, w: 2.4, h: 1.75, fontSize: 14, color: P.muted, valign: "top" });
});
T(s, "Résultat : PASS sur les vraies données, FAIL sur la version piégée. Le modèle ne voit jamais le jour qu'il prédit.", { x: M, y: 5.6, w: 12.1, h: 0.5, fontSize: 16, bold: true, color: P.ink });
s.addNotes("Annexe. Réponse à « comment savez-vous qu'il n'y a pas de fuite ? ».");

// A3. model comparison
s = annex("Comparaison des modèles sur le test (juin 2023 → déc. 2024)", "modèle");
const mrows = [
  ["Modèle", "PR-AUC", "Rappel @ 10 %", "Nouveaux départs @ 10 %"],
  ["LightGBM (choisi sur la validation)", "0,139", "41,8 %", "34,2 %"],
  ["Régression logistique", "0,143", "41,4 %", "-"],
  ["Forêt aléatoire", "0,141", "42,6 %", "-"],
  ["Carte historique des feux (climatologie)", "0,083", "35,3 %", "28,1 %"],
  ["Indice chaud-sec-venté", "0,021", "8,0 %", "9,9 %"],
];
s.addTable(mrows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || i === 1, align: j ? "center" : "left", color: i === 0 ? "FFFFFF" : P.ink, fill: { color: i === 0 ? P.th : (i === 1 ? P.panel : P.bg) } } }))), {
  x: M, y: 1.75, w: 8.3, colW: [3.5, 1.3, 1.6, 1.9], fontFace: P.body, fontSize: 13, border: { type: "solid", pt: 0.5, color: P.rule }, valign: "middle", margin: 0.08, rowH: 0.6,
});
T(s, [
  { text: "933 feux de test, taux de base 1,64 %.", options: { breakLine: true } },
  { text: "Les trois modèles sont à égalité : le gain vient des variables, pas de l'algorithme.", options: { breakLine: true } },
  { text: "LightGBM a été choisi sur la validation (janv.–mai 2023), avant de regarder le test." },
], { x: 9.2, y: 1.75, w: 3.55, h: 2.2, fontSize: 13, color: P.ink, valign: "top", paraSpaceAfter: 6 });
s.addChart(pres.charts.BAR, [{ name: "Part du gain (%)", labels: ["température max", "nb de feux 3 j", "puissance radiative", "gouvernorat", "feu sur 1 an", "nb de feux 7 j", "feu sur 7 jours"], values: [3.5, 3.8, 4.5, 5.4, 5.8, 13.9, 32.6] }], {
  ...chartBase, x: 9.05, y: 4.05, w: 3.75, h: 2.85, barDir: "bar", barGapWidthPct: 35, chartColors: [P.fire], showTitle: true, title: "Variables les plus utiles (% du gain)", titleFontSize: 11, dataLabelFormatCode: "0", catAxisLabelFontSize: 10, dataLabelFontSize: 10, showLegend: false, valAxisMaxVal: 42,
});
s.addNotes("Annexe. Variables les plus utiles : les feux récents dominent, puis la saison et la sécheresse.");

// A4. D45 rule + full table
s = annex("La règle fixée avant le test (D45) et le détail de l'été 2023", "évaluation");
const brows = [
  ["Stratégie", "Tous les feux ≤ 20 km", "Distance moyenne", "Nouveaux départs ≤ 20 km"],
  ["Bases fixes", "46,7 % [40,1 ; 53,9]", "20,8 km", "49,3 %"],
  ["Agents + carte historique", "59,3 % [52,1 ; 66,4]", "11,7 km", "53,7 %"],
  ["NAR", "65,2 % [57,0 ; 72,8]", "10,8 km", "44,8 %"],
  ["NAR prévention (3 jours)", "44,4 % [36,4 ; 52,3]", "15,9 km", "53,7 %"],
];
s.addTable(brows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || i === 3, align: j ? "center" : "left", color: i === 0 ? "FFFFFF" : P.ink, fill: { color: i === 0 ? P.th : (i === 3 ? P.panel : P.bg) } } }))), {
  x: M, y: 1.75, w: 12.1, colW: [3.4, 3.1, 2.3, 3.3], fontFace: P.body, fontSize: 14, border: { type: "solid", pt: 0.5, color: P.rule }, valign: "middle", margin: 0.08, rowH: 0.55,
});
panel(s, M, 4.75, 12.1, 1.95, "règle D45");
T(s, [
  { text: "Règle écrite avant de voir 2023 : ", options: { bold: true } },
  { text: "NAR doit battre les bases fixes ET la carte historique, avec un intervalle à 95 % du gain apparié entièrement au-dessus de 0 (135 feux, 67 nouveaux départs).", options: { breakLine: true } },
  { text: "Verdict : ", options: { bold: true } },
  { text: "+18,5 [8,4 ; 28,3] face aux bases fixes, prouvé ; +5,9 [−2,7 ; 14,7] face à la carte historique, non prouvé. Prévention : +4,5 et +0,0, non prouvés. Règle non remplie, et rapportée telle quelle." },
], { x: M + 0.3, y: 4.92, w: 11.5, h: 1.65, fontSize: 14, color: P.ink, valign: "top", paraSpaceAfter: 6 });
s.addNotes("Annexe. Sur l'été 2022 (données de développement), le gain face à la carte historique était prouvé (+7,0) ; avec 135 feux en 2023 au lieu de 314, l'intervalle a doublé.");

// A4b. a real Contract-Net
s = annex("Une vraie négociation : Béja emprunte une patrouille", "agents");
const cn = [
  ["0 ms", "Béja → Jendouba, Bizerte, Le Kef", "APPEL D'OFFRES", "il me manque une unité pour la cellule c_3675_0925 (risque 7 %)", P.patrol],
  ["5 ms", "Jendouba → Béja", "PROPOSITION", "P-JEND-2, à 50 km", P.muted],
  ["8 ms", "Bizerte → Béja", "PROPOSITION", "P-SEJN-1, à 34 km", P.muted],
  ["13 ms", "Le Kef → Béja", "PROPOSITION", "P-LEKE-1, à 79 km", P.muted],
  ["23 ms", "Béja → Bizerte", "ACCEPTATION", "la plus proche gagne : P-SEJN-1", P.fire],
  ["26 ms", "Bizerte → Béja", "FAIT", "P-SEJN-1 part ; Jendouba et Le Kef reçoivent un refus", "2E7D32"],
];
cn.forEach(([t, who, act, what, col], i) => {
  const y = 1.75 + i * 0.75;
  panel(s, M, y, 12.1, 0.62, "message " + (i + 1));
  T(s, t, { x: M + 0.2, y: y + 0.11, w: 0.8, h: 0.4, fontFace: "Consolas", fontSize: 13, color: P.muted, valign: "middle" });
  T(s, who, { x: M + 1.05, y: y + 0.11, w: 3.6, h: 0.4, fontSize: 14, bold: true, valign: "middle" });
  s.addText(act, { shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: 0.05, x: M + 4.7, y: y + 0.12, w: 1.9, h: 0.38, fill: { color: col }, line: { color: col, width: 0 }, color: "FFFFFF", fontFace: P.body, fontSize: 11, bold: true, align: "center", valign: "middle", margin: 0 });
  T(s, what, { x: M + 6.8, y: y + 0.11, w: 5.1, h: 0.4, fontSize: 14, valign: "middle" });
});
T(s, "Tout l'échange dure 27 ms et passe par Redis Streams ; chaque message est rejouable. La veille de l'incendie de Jendouba (24–26 juillet).", { x: M, y: 6.35, w: 12.1, h: 0.45, fontSize: 14, color: P.muted, italic: true });
s.addNotes("Annexe. Réponse à « comment les agents négocient ? » : protocole Contract-Net (appel d'offres, propositions, attribution au plus proche, confirmation). Trace complète : docs/evidence/S07_contract_net_trace_2023.txt.");

// A5. robustness
s = annex("Une démo qui ne casse pas : une commande, six vérifications", "robustesse");
const smoke = [
  ["OK", "Conteneurs Docker", "les 6 tournent"],
  ["OK", "HDFS", "variables, météo nettoyée et modèles présents"],
  ["OK", "MongoDB", "98 cellules, risque dès 2023, plans des 4 régions"],
  ["OK", "Redis", "répond au PING"],
  ["OK", "API", "6 routes en moins de 300 ms, backtest été 2023"],
  ["OK", "Tableau de bord", "page servie"],
];
panel(s, M, 1.75, 6.4, 4.65, "test de fumée", P.dark);
T(s, "scripts\\start.ps1  →  SMOKE TEST PASS", { x: M + 0.3, y: 1.92, w: 5.9, h: 0.4, fontFace: "Consolas", fontSize: 14, bold: true, color: P.darkInk });
smoke.forEach(([ok, a, b], i) => {
  const y = 2.5 + i * 0.6;
  T(s, ok, { x: M + 0.3, y, w: 0.5, h: 0.4, fontFace: "Consolas", fontSize: 14, bold: true, color: P.low });
  T(s, a, { x: M + 0.85, y, w: 1.9, h: 0.4, fontFace: "Consolas", fontSize: 13, color: P.darkInk });
  T(s, b, { x: M + 2.8, y, w: 3.4, h: 0.4, fontFace: "Consolas", fontSize: 12, color: P.darkMuted });
});
screen(s, CAP + "c_api_docs.png", 7.4, 1.75, 5.35, 2.824, "Documentation de l'API NAR (FastAPI)");
T(s, "3 démarrages à froid de suite : PASS en 68, 75 et 71 s. API : p95 ≤ 59 ms. Vidéo de secours de la démo prête.", { x: 7.4, y: 4.8, w: 5.35, h: 0.85, fontSize: 14, color: P.ink, valign: "top" });
s.addNotes("Annexe. Réponse à « et si ça plante pendant la démo ? ».");
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, {
    name: "NAR " + VARIANT,
    colors: { dk1: P.ink, lt1: P.bg === "16120F" ? "FFFFFF" : P.bg, dk2: P.patrol, lt2: P.panel, accent1: P.fire, accent2: P.amber, accent3: P.patrol,
      accent4: P.baseline, accent5: P.low, accent6: P.muted, hlink: P.patrol, folHlink: P.muted },
  });
  console.log("written", OUT);
})();
