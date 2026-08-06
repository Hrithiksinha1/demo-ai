import { afterEach, describe, expect, it, vi } from "vitest";
import { activateResume, deleteResume, listResumes, uploadResume } from "./resumeApi";

function jsonResponse(body: unknown, ok = true, status = 200) {
  return { ok, status, json: async () => body } as Response;
}

describe("resumeApi", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("maps a successful upload response to camelCase", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse({
          id: "1",
          filename: "resume.pdf",
          content_type: "application/pdf",
          is_active: true,
          uploaded_at: "2026-01-01T00:00:00Z",
          has_structured_profile: true,
        }),
      ),
    );

    const file = new File(["content"], "resume.pdf", { type: "application/pdf" });
    const result = await uploadResume(file);

    expect(result).toEqual({
      id: "1",
      filename: "resume.pdf",
      contentType: "application/pdf",
      isActive: true,
      uploadedAt: "2026-01-01T00:00:00Z",
      hasStructuredProfile: true,
    });
  });

  it("throws the server-provided detail message on a failed upload", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(jsonResponse({ detail: "Unsupported file type: image/png" }, false, 400)),
    );

    const file = new File(["content"], "resume.png", { type: "image/png" });
    await expect(uploadResume(file)).rejects.toThrow("Unsupported file type: image/png");
  });

  it("lists resumes mapped to camelCase", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        jsonResponse([
          {
            id: "1",
            filename: "resume.pdf",
            content_type: "application/pdf",
            is_active: false,
            uploaded_at: "2026-01-01T00:00:00Z",
            has_structured_profile: false,
          },
        ]),
      ),
    );

    const resumes = await listResumes();

    expect(resumes).toHaveLength(1);
    expect(resumes[0].isActive).toBe(false);
  });

  it("activates a resume via PATCH", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      jsonResponse({
        id: "1",
        filename: "resume.pdf",
        content_type: "application/pdf",
        is_active: true,
        uploaded_at: "2026-01-01T00:00:00Z",
        has_structured_profile: false,
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await activateResume("1");

    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("/api/resumes/1/activate"), { method: "PATCH" });
  });

  it("throws when delete fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(jsonResponse({ detail: "Resume not found." }, false, 404)));

    await expect(deleteResume("missing")).rejects.toThrow("Resume not found.");
  });
});
