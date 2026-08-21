import { PIPELINE_STEPS, pipelineMark, type PipelineMark } from "../../services/jobs";

const SYMBOL: Record<PipelineMark, string> = {
  done: "✓",
  active: "●",
  todo: "○",
};

export function JobPipeline({ status }: { status: string }) {
  return (
    <ol className="pipeline">
      {PIPELINE_STEPS.map((step) => {
        const mark = pipelineMark(status, step.id);
        return (
          <li key={step.id} className={`step ${mark}`}>
            <span className="step-mark">{SYMBOL[mark]}</span> {step.label}
          </li>
        );
      })}
    </ol>
  );
}
