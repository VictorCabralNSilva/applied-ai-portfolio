import { prepareRanking, scoreRules, summarize } from "./jev-ranking.mjs";

const get = (id) => document.getElementById(id);
const scenario = get("scenario");
const cutoff = get("threshold");
const onlySelected = get("selected-only");
const liveButton = get("live-button");
const liveMessage = get("live-message");
const labels = { segmento: "Nicho", objetivo: "Objetivo", formato: "Formato" };
const liveRequested = ["localhost", "127.0.0.1"].includes(location.hostname)
  && new URLSearchParams(location.search).has("live");
const liveRankings = new Map();
let data;
let pendingCase = null;
let liveFailure = null;

function element(tag, text, cssClass) {
  const item = document.createElement(tag);
  if (text !== undefined) item.textContent = text;
  if (cssClass) item.className = cssClass;
  return item;
}

function pair(label, value) {
  const item = element("div");
  item.append(element("dt", label), element("dd", value));
  return item;
}

function renderRows(container, rows) {
  const visible = rows.map((entry, index) => ({ entry, index }))
    .filter(({ entry }) => !onlySelected.checked || entry.selected);
  if (!visible.length) {
    container.replaceChildren(element("li", "Nenhuma referência atingiu o corte.", "empty"));
    return;
  }
  container.replaceChildren(...visible.map(({ entry, index }) => {
    const row = element("li", undefined, "row");
    const description = element("div");
    const details = element("details");
    details.append(
      element("summary", "Ver referência " + entry.id),
      element("p", entry.description),
      element("p", "Fonte fictícia · " + entry.source)
    );
    description.append(element("h4", entry.title), element("p", entry.reason, "reason"), details);
    const score = element("div", entry.score, "score");
    score.append(element("small", entry.selected ? "Incluída" : "Abaixo", entry.selected ? "chosen" : undefined));
    row.append(element("span", String(index + 1).padStart(2, "0"), "rank-position"), description, score);
    return row;
  }));
}

function render() {
  const current = data.cases.find(({ id }) => id === scenario.value);
  const threshold = Number(cutoff.value);
  const live = liveRankings.get(current.id);
  const rules = prepareRanking(data.catalog, scoreRules(current.briefing, data.catalog, data.criteria), threshold);
  const ai = prepareRanking(data.catalog, live?.scores ?? current.scores, threshold);
  const stats = summarize(rules, ai);
  get("scenario-note").textContent = current.description;
  get("brief-facts").replaceChildren(...Object.entries(current.briefing).map(([key, value]) => pair(labels[key], value)));
  get("threshold-value").textContent = threshold + " / 100";
  get("provenance").textContent = live
    ? "IA ao vivo · " + live.model + (live.reused ? " · Resposta reaproveitada" : "")
    : "IA pré-gerada com " + data.credits + " · 8 referências fictícias";
  get("metrics").replaceChildren(
    pair("Selecionadas por regras", stats.rulesSelected),
    pair("Selecionadas por IA", stats.aiSelected),
    pair("Em comum no top 3", stats.sharedTop + " / 3")
  );
  renderRows(get("rules-results"), rules);
  renderRows(get("ai-results"), ai);
  liveButton.disabled = pendingCase !== null;
  const message = pendingCase === current.id ? "Consultando o modelo para este briefing…"
    : liveFailure === current.id ? "A execução ao vivo falhou. Confira a configuração do servidor e tente novamente."
      : "";
  liveMessage.textContent = message;
  liveMessage.hidden = !message;
}

async function requestLive() {
  if (pendingCase !== null) return;
  const id = scenario.value;
  pendingCase = id;
  liveFailure = null;
  render();
  try {
    const response = await fetch("./api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ case: id }),
    });
    if (!response.ok) throw new Error("Falha no servidor.");
    const result = await response.json();
    prepareRanking(data.catalog, result.scores, Number(cutoff.value));
    liveRankings.set(id, result);
  } catch {
    liveFailure = id;
  } finally {
    pendingCase = null;
    render();
  }
}

async function start() {
  const response = await fetch("./jev-data.json");
  if (!response.ok) throw new Error("Catálogo indisponível.");
  data = await response.json();
  for (const item of data.cases) {
    prepareRanking(data.catalog, item.scores, data.threshold);
    const option = element("option", item.label);
    option.value = item.id;
    scenario.append(option);
  }
  cutoff.value = data.threshold;
  get("criteria").textContent = "Pesos em ambos os métodos · "
    + Object.entries(data.criteria).map(([field, weight]) => labels[field] + " " + weight).join(" · ");
  scenario.addEventListener("change", render);
  cutoff.addEventListener("input", render);
  onlySelected.addEventListener("change", render);
  render();
  get("workspace").hidden = false;

  if (liveRequested) {
    try {
      const status = await fetch("./api/status");
      const configuration = status.ok && await status.json();
      if (configuration?.enabled) {
        liveButton.hidden = false;
        liveButton.addEventListener("click", requestLive);
      }
    } catch {
      // The public and offline comparisons remain available.
    }
  }
}

start().catch(() => { get("load-error").hidden = false; });
