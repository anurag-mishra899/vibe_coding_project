import { BASE_URL } from "../../lib/api-client";

export type StreamEvent =
  | { type: "status"; message: string }
  | { type: "token"; value: string }
  | { type: "complete"; message: unknown; user_message?: unknown }
  | { type: "error"; message: string };

interface StreamOptions {
  token: string;
  onEvent: (event: StreamEvent) => void;
}

export async function streamChatMessage(
  sessionId: number,
  question: string,
  options: StreamOptions,
): Promise<void> {
  const response = await fetch(`${BASE_URL}/sessions/${sessionId}/messages`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${options.token}`,
    },
    body: JSON.stringify({ question }),
  });

  if (!response.body) {
    throw new Error("Streaming not supported by the browser.");
  }

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || "Failed to stream response.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        break;
      }

      buffer += decoder.decode(value, { stream: true });
      let newlineIndex = buffer.indexOf("\n");

      while (newlineIndex !== -1) {
        const line = buffer.slice(0, newlineIndex).trim();
        buffer = buffer.slice(newlineIndex + 1);
        newlineIndex = buffer.indexOf("\n");

        if (!line) {
          continue;
        }

        try {
          const parsed = JSON.parse(line) as StreamEvent;
          options.onEvent(parsed);
        } catch (error) {
          console.error("Failed to parse stream chunk", error, line);
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}
