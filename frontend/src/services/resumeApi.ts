const apiBase = import.meta.env.VITE_API_BASE_URL ?? "";

export type ResumeSummary = {
  id: string;
  filename: string;
  contentType: string;
  isActive: boolean;
  uploadedAt: string;
  hasStructuredProfile: boolean;
};

type ResumeSummaryResponse = {
  id: string;
  filename: string;
  content_type: string;
  is_active: boolean;
  uploaded_at: string;
  has_structured_profile: boolean;
};

function toResumeSummary(data: ResumeSummaryResponse): ResumeSummary {
  return {
    id: data.id,
    filename: data.filename,
    contentType: data.content_type,
    isActive: data.is_active,
    uploadedAt: data.uploaded_at,
    hasStructuredProfile: data.has_structured_profile,
  };
}

async function parseErrorDetail(response: Response, fallback: string): Promise<string> {
  const body = await response.json().catch(() => null);
  return body?.detail ?? fallback;
}

export async function uploadResume(file: File): Promise<ResumeSummary> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${apiBase}/api/resumes`, { method: "POST", body: formData });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to upload resume."));
  }
  return toResumeSummary(await response.json());
}

export async function listResumes(): Promise<ResumeSummary[]> {
  const response = await fetch(`${apiBase}/api/resumes`);
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to load resumes."));
  }
  const data: ResumeSummaryResponse[] = await response.json();
  return data.map(toResumeSummary);
}

export async function activateResume(id: string): Promise<ResumeSummary> {
  const response = await fetch(`${apiBase}/api/resumes/${id}/activate`, { method: "PATCH" });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to activate resume."));
  }
  return toResumeSummary(await response.json());
}

export async function deleteResume(id: string): Promise<void> {
  const response = await fetch(`${apiBase}/api/resumes/${id}`, { method: "DELETE" });
  if (!response.ok) {
    throw new Error(await parseErrorDetail(response, "Failed to delete resume."));
  }
}
