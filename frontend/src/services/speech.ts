import * as SpeechSDK from "microsoft-cognitiveservices-speech-sdk";
import { getSpeechToken } from "./api";

type SpeechCallbacks = {
  onPartial: (text: string) => void;
  onFinal: (text: string) => void;
  onError: (message: string) => void;
  onNotice?: (message: string) => void;
};

export type SpeechHandle = {
  start: () => Promise<void>;
  stop: () => Promise<void>;
};

export function isSpeechRecognitionSupported() {
  return typeof navigator !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia);
}

type BrowserRecognition = {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  start: () => void;
  stop: () => void;
  onresult: ((event: any) => void) | null;
  onerror: ((event: any) => void) | null;
  onend: (() => void) | null;
};

function browserRecognitionConstructor(): (new () => BrowserRecognition) | undefined {
  if (typeof window === "undefined") return undefined;
  const scope = window as unknown as Record<string, new () => BrowserRecognition>;
  return scope.SpeechRecognition ?? scope.webkitSpeechRecognition;
}

export function isBrowserRecognitionAvailable() {
  return Boolean(browserRecognitionConstructor());
}

export async function createSpeechRecognizer(callbacks: SpeechCallbacks): Promise<SpeechHandle> {
  if (!isSpeechRecognitionSupported()) {
    throw new Error("Microphone capture is not supported in this browser.");
  }

  try {
    return await createAzureRecognizer(callbacks);
  } catch (caught) {
    // Azure Speech is the better recognizer, but an unconfigured or rejected key
    // should not leave the user with dead Start/Stop buttons when the browser
    // can do continuous recognition on its own.
    if (!isBrowserRecognitionAvailable()) throw caught;
    const reason = caught instanceof Error ? caught.message : "Azure Speech is unavailable.";
    callbacks.onNotice?.(`${reason} Falling back to built-in browser speech recognition.`);
    return createBrowserRecognizer(callbacks);
  }
}

async function createAzureRecognizer(callbacks: SpeechCallbacks): Promise<SpeechHandle> {
  const token = await getSpeechToken();
  const speechConfig = SpeechSDK.SpeechConfig.fromAuthorizationToken(token.token, token.region);
  speechConfig.speechRecognitionLanguage = token.language;

  const audioConfig = SpeechSDK.AudioConfig.fromDefaultMicrophoneInput();
  const recognizer = new SpeechSDK.SpeechRecognizer(speechConfig, audioConfig);

  recognizer.recognizing = (_, event) => {
    if (event.result.text) callbacks.onPartial(event.result.text);
  };

  recognizer.recognized = (_, event) => {
    if (event.result.reason === SpeechSDK.ResultReason.RecognizedSpeech && event.result.text) {
      callbacks.onFinal(event.result.text);
    }
  };

  recognizer.canceled = (_, event) => {
    callbacks.onError(event.errorDetails || "Speech recognition was canceled.");
  };

  return {
    start: () =>
      new Promise((resolve, reject) => {
        recognizer.startContinuousRecognitionAsync(resolve, reject);
      }),
    stop: () =>
      new Promise((resolve, reject) => {
        recognizer.stopContinuousRecognitionAsync(() => {
          recognizer.close();
          resolve();
        }, reject);
      }),
  };
}

function createBrowserRecognizer(callbacks: SpeechCallbacks): SpeechHandle {
  const Recognition = browserRecognitionConstructor();
  if (!Recognition) throw new Error("Browser speech recognition is not available.");

  const recognition = new Recognition();
  recognition.continuous = true;
  recognition.interimResults = true;
  recognition.lang = "en-US";

  // The browser API stops on its own after a pause; restart until we are asked
  // to stop so "Start Listening" stays continuous like the Azure recognizer.
  let stopped = false;

  recognition.onresult = (event: any) => {
    for (let index = event.resultIndex; index < event.results.length; index += 1) {
      const result = event.results[index];
      const text = result[0]?.transcript?.trim();
      if (!text) continue;
      if (result.isFinal) callbacks.onFinal(text);
      else callbacks.onPartial(text);
    }
  };

  recognition.onerror = (event: any) => {
    if (event?.error === "no-speech" || event?.error === "aborted") return;
    callbacks.onError(event?.error ? `Speech recognition error: ${event.error}` : "Speech recognition failed.");
  };

  recognition.onend = () => {
    if (!stopped) recognition.start();
  };

  return {
    start: async () => {
      stopped = false;
      recognition.start();
    },
    stop: async () => {
      stopped = true;
      recognition.stop();
    },
  };
}
