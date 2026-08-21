export type JobReport = {
  job_id: string;
  markdown: string;
  written: boolean;
  repairs: number;
};

export async function getJobReport(jobId: string, fetcher: typeof fetch = fetch): Promise<JobReport> {
  const response = await fetcher(`/jobs/${encodeURIComponent(jobId)}/report`);
  if (!response.ok) {
    throw new Error(`report failed: ${response.status}`);
  }
  return (await response.json()) as JobReport;
}
