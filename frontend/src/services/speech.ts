import * as SpeechSDK from "microsoft-cognitiveservices-speech-sdk";
import { getSpeechToken } from "./api";

type SpeechCallbacks = {
  onPartial: (text: string) => void;
  onFinal: (text: string) => void;
  onError: (message: string) => void;
};

export type SpeechHandle = {
  start: () => Promise<void>;
  stop: () => Promise<void>;
};

export function isSpeechRecognitionSupported() {
  return typeof navigator !== "undefined" && Boolean(navigator.mediaDevices?.getUserMedia);
}

export async function createSpeechRecognizer(callbacks: SpeechCallbacks): Promise<SpeechHandle> {
  if (!isSpeechRecognitionSupported()) {
    throw new Error("Microphone capture is not supported in this browser.");
  }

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
