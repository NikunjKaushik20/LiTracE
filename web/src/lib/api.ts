import type { DirectionProposal, ResearchDirection } from "./types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export async function proposeDirections(topic: string): Promise<DirectionProposal> {
  const res = await fetch(`${API_URL}/directions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic }),
  });
  if (!res.ok) throw new Error(`Failed to propose directions (${res.status})`);
  return res.json();
}

export async function startRun(
  topic: string,
  direction: ResearchDirection,
  mode: "paper" | "study"
): Promise<{ job_id: string }> {
  const res = await fetch(`${API_URL}/run/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ topic, direction, mode }),
  });
  if (!res.ok) throw new Error(`Failed to start run (${res.status})`);
  return res.json();
}

export function streamUrl(jobId: string): string {
  return `${API_URL}/run/stream/${jobId}`;
}
