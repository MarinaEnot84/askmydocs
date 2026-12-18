export type StreamEvent =
  | { event: "message"; data: { delta: string } }
  | {
      event: "sources";
      data: Array<{
        id: number;
        source: string;
        chunk: number;
        score: number;
        text: string;
      }>;
    }
  | { event: "done"; data: Record<string, never> }
  | { event: "error"; data: { error: string } };

export async function* streamChat(
  question: string,
  history: { role: string; content: string }[],
  tenantId = "default",
  hybrid = true
): AsyncGenerator<StreamEvent> {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      question,
      history,
      tenant_id: tenantId,
      hybrid,
    }),
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  }
  if (!res.body) {
    throw new Error("No response body");
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buf = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });

    const parts = buf.split("\n\n");
    buf = parts.pop() || "";

    for (const part of parts) {
      let event = "message";
      let data = "";
      for (const line of part.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (data) {
        yield { event, data: JSON.parse(data) } as StreamEvent;
      }
    }
  }
}