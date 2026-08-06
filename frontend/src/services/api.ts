type SpeechToken = {
  token: string;
  region: string;
  language: string;
};

const apiBase = import.meta.env.VITE_API_BASE_URL ?? "";

export async function healthCheck() {
  const response = await fetch(`${apiBase}/api/health`);
  return response.json();
}

export async function getSpeechToken(): Promise<SpeechToken> {
  const response = await fetch(`${apiBase}/api/speech-token`);
  if (!response.ok) {
    // The backend explains what is actually wrong (missing key, rejected key);
    // passing that through beats a generic failure the user cannot act on.
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? "Unable to fetch Azure Speech token.");
  }
  return response.json();
}
