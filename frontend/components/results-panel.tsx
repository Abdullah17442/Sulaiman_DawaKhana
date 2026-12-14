import { PredictionCard } from "@/components/prediction-card";
import type { PredictionResult } from "@/types/api";

export function ResultsPanel({ predictions }: { predictions: PredictionResult[] }) {
  const newestFirst = [...predictions].sort((a, b) => b.created_at.localeCompare(a.created_at));

  return (
    <section className="results-panel" aria-labelledby="results-title">
      <h2 id="results-title">Model results</h2>
      {newestFirst.length === 0
        ? <p className="results-empty">No model results yet</p>
        : newestFirst.map((prediction) => <PredictionCard key={prediction.prediction_id} prediction={prediction} />)}
    </section>
  );
}
