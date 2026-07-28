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
    throw new Error("Unable to fetch Azure Speech token.");
  }
  return response.json();
}
