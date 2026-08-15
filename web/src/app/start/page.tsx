"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { DirectionCards } from "@/components/DirectionCards";
import { LiveProgress } from "@/components/LiveProgress";
import { ModeSelect } from "@/components/ModeSelect";
import { PromptScreen } from "@/components/start/PromptScreen";
import { ReportView } from "@/components/ReportView";
import { proposeDirections, startRun } from "@/lib/api";
import type { ResearchDirection, SpecialistPersona } from "@/lib/types";
import { useRunStream } from "@/lib/useRunStream";

type Step = "prompt" | "directions" | "mode" | "progress" | "report";

function StartFlow() {
  const initialTopic = useSearchParams().get("topic") ?? "";

  const [step, setStep] = useState<Step>("prompt");
  const [topic, setTopic] = useState("");
  const [directions, setDirections] = useState<ResearchDirection[] | null>(null);
  const [specialists, setSpecialists] = useState<SpecialistPersona[]>([]);
  const [direction, setDirection] = useState<ResearchDirection | null>(null);
  const [mode, setMode] = useState<"study" | "paper">("study");
  const [jobId, setJobId] = useState<string | null>(null);
  const [loadingDirections, setLoadingDirections] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const stream = useRunStream(jobId);

  useEffect(() => {
    if (stream.finished && stream.result) setStep("report");
  }, [stream.finished, stream.result]);

  async function handleTopicSubmit(t: string) {
    setTopic(t);
    setLoadingDirections(true);
    setError(null);
    try {
      const proposal = await proposeDirections(t);
      setDirections(proposal.directions);
      setSpecialists(proposal.specialists);
      setStep("directions");
    } catch {
      setError("Couldn't reach the backend — is the API running on localhost:8000?");
    } finally {
      setLoadingDirections(false);
    }
  }

  async function handleRun(chosenMode: "study" | "paper") {
    if (!direction) return;
    setMode(chosenMode);
    try {
      const { job_id } = await startRun(topic, direction, chosenMode);
      setJobId(job_id);
      setStep("progress");
    } catch {
      setError("Couldn't start the run — is the API running?");
    }
  }

  if (error) {
    return (
      <div className="mx-auto flex min-h-screen max-w-md flex-col items-center justify-center px-6 text-center">
        <p className="text-sm text-danger">{error}</p>
        <button
          onClick={() => setError(null)}
          className="mt-4 text-xs text-text-muted underline underline-offset-4 hover:text-accent"
        >
          Try again
        </button>
      </div>
    );
  }

  switch (step) {
    case "prompt":
      return <PromptScreen onSubmit={handleTopicSubmit} loading={loadingDirections} initialTopic={initialTopic} />;
    case "directions":
      return (
        <DirectionCards
          topic={topic}
          directions={directions!}
          specialists={specialists}
          onContinue={(d) => {
            setDirection(d);
            setStep("mode");
          }}
        />
      );
    case "mode":
      return <ModeSelect direction={direction!} onRun={handleRun} />;
    case "progress":
      return <LiveProgress mode={mode} stream={stream} />;
    case "report":
      return <ReportView run={stream.result!} />;
  }
}

export default function StartPage() {
  return (
    <Suspense fallback={null}>
      <StartFlow />
    </Suspense>
  );
}
