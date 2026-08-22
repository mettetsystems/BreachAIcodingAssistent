export type CodingSession = {
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
  latest_job_id: string | null;
  iteration_count: number;
  archived: boolean;
};

export type SessionJob = {
  job_id: string;
  title: string;
  status: string;
  iteration?: number;
  parent_job_id?: string | null;
  session_id?: string | null;
  updated_at: string;
};

export type SessionDetail = {
  session: CodingSession;
  jobs: SessionJob[];
};

export type IterateResult = {
  session: CodingSession;
  job: SessionJob;
  prompt: { prompt_id: string; title: string; optimized_prompt: string };
};

export type HandoffResult = {
  session_id: string;
  job_id: string;
  markdown: string;
  written: boolean;
  path: string | null;
};

export async function listSessions(
  fetcher: typeof fetch = fetch,
  includeArchived = false,
): Promise<CodingSession[]> {
  const query = includeArchived ? "?include_archived=true" : "";
  const response = await fetcher(`/sessions${query}`);
  if (!response.ok) {
    throw new Error(`sessions failed: ${response.status}`);
  }
  return (await response.json()) as CodingSession[];
}

export async function getSession(
  sessionId: string,
  fetcher: typeof fetch = fetch,
): Promise<SessionDetail> {
  const response = await fetcher(`/sessions/${encodeURIComponent(sessionId)}`);
  if (!response.ok) {
    throw new Error(`session failed: ${response.status}`);
  }
  return (await response.json()) as SessionDetail;
}

export async function iterateSession(
  sessionId: string,
  body: { objective?: string; title?: string; queue?: boolean; source_job_id?: string } = {},
  fetcher: typeof fetch = fetch,
): Promise<IterateResult> {
  const response = await fetcher(`/sessions/${encodeURIComponent(sessionId)}/iterate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    throw new Error(`iterate failed: ${response.status}`);
  }
  return (await response.json()) as IterateResult;
}

export async function archiveSession(
  sessionId: string,
  fetcher: typeof fetch = fetch,
): Promise<CodingSession> {
  const response = await fetcher(`/sessions/${encodeURIComponent(sessionId)}/archive`, {
    method: "POST",
  });
  if (!response.ok) {
    throw new Error(`archive failed: ${response.status}`);
  }
  return (await response.json()) as CodingSession;
}

export async function getSessionHandoff(
  sessionId: string,
  fetcher: typeof fetch = fetch,
): Promise<HandoffResult> {
  const response = await fetcher(`/sessions/${encodeURIComponent(sessionId)}/handoff`);
  if (!response.ok) {
    throw new Error(`handoff failed: ${response.status}`);
  }
  return (await response.json()) as HandoffResult;
}
