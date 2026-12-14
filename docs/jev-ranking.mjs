export function scoreRules(briefing, catalog, criteria) {
  return catalog.map((reference) => {
    const matches = Object.entries(criteria).filter(([field]) =>
      reference[field].toLocaleLowerCase("pt-BR") === briefing[field].toLocaleLowerCase("pt-BR")
    );
    return {
      id: reference.id,
      score: matches.reduce((sum, [, weight]) => sum + weight, 0),
      reason: "Campos correspondentes: " + (matches.map(([field]) => field).join(", ") || "nenhum"),
    };
  });
}

export function prepareRanking(catalog, scores, threshold) {
  const references = new Map(catalog.map((reference) => [reference.id, reference]));
  const seen = new Set();
  const ranking = scores.map(({ id, score, reason }) => {
    if (!references.has(id) || seen.has(id) || !Number.isInteger(score)
      || score < 0 || score > 100 || typeof reason !== "string" || !reason.trim()) {
      throw new Error("Resultado de classificação inválido.");
    }
    seen.add(id);
    return { ...references.get(id), score, reason, selected: score >= threshold };
  });
  if (seen.size !== references.size) throw new Error("A classificação não cobriu o catálogo.");
  return ranking.sort((left, right) => right.score - left.score || left.id.localeCompare(right.id));
}

export function summarize(rules, ai) {
  const topRules = new Set(rules.slice(0, 3).map(({ id }) => id));
  return {
    rulesSelected: rules.filter(({ selected }) => selected).length,
    aiSelected: ai.filter(({ selected }) => selected).length,
    sharedTop: ai.slice(0, 3).filter(({ id }) => topRules.has(id)).length,
  };
}
