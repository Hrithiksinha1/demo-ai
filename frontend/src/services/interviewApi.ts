const apiBase = import.meta.env.VITE_API_BASE_URL ?? "";

export type InterviewSummary = {
  id: string;
  title: string;
  startedAt: string;
  endedAt: string | null;
  createdAt: string;
};

export type InterviewTranscriptItem = {
  id: string;
  speaker: string;
  text: string;
  isQuestion: boolean;
  timestamp: string;
  answerText: string | null;
};

export type InterviewDetail = InterviewSummary & {
  transcriptItems: InterviewTranscriptItem[];
};

type InterviewSummaryResponse = {
  id: string;
  title: string;
  started_at: string;
  ended_at: string | null;
  created_at: string;
};

type InterviewDetailResponse = InterviewSummaryResponse & {
  transcript_items: {
    id: string;
    speaker: string;
    text: string;
    is_question: boolean;
    timestamp: string;
    answer_text: string | null;
  }[];
};

function toSummary(data: InterviewSummaryResponse): InterviewSummary {
  return {
    id: data.id,
    title: data.title,
    startedAt: data.started_at,
    endedAt: data.ended_at,
    createdAt: data.created_at,
  };
}

async function parseErrorDetail(response: Response, fallback: string): Promise<string> {
  const body = await response.json().catch(() => null);
  return body?.detail ?? fallback;
}

export async function listInterviews(): Promise<InterviewSummary[]> {
  const response = await fetch(`${apiBase}/api/interviews`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to load interview history."));
  }
  const data: InterviewSummaryResponse[] = await response.json();
  return data.map(toSummary);
}

export async function getInterview(id: string): Promise<InterviewDetail> {
  const response = await fetch(`${apiBase}/api/interviews/${id}`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to load interview."));
  }
  const data: InterviewDetailResponse = await response.json();
  return {
    ...toSummary(data),
    transcriptItems: data.transcript_items.map((item) => ({
      id: item.id,
      speaker: item.speaker,
      text: item.text,
      isQuestion: item.is_question,
      timestamp: item.timestamp,
      answerText: item.answer_text,
    })),
  };
}

export async function deleteInterview(id: string): Promise<void> {
  const response = await fetch(`${apiBase}/api/interviews/${id}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to delete interview."));
  }
}

export async function renameInterview(id: string, title: string): Promise<InterviewSummary> {
  const response = await fetch(`${apiBase}/api/interviews/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to rename interview."));
  }
  return toSummary(await response.json());
}
