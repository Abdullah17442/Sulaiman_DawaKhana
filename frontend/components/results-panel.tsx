import type { PredictionResult } from "@/types/api";

export function ResultsPanel({ predictions: _predictions }: { predictions: PredictionResult[] }) {
  return (
    <section className="results-panel" aria-labelledby="results-title">
      <h2 id="results-title">Model results</h2>
      <p className="results-empty">No model results yet</p>
    </section>
  );
}
