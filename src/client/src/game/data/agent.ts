import type { AgentDelta, AgentStreamError, AgentToolCall, Conversation } from "@shared/types/contracts";
import { jsonBody, request, stream } from "@/shared/api/request";

export interface Listener {
  text(words: string): void;
  tool(name: string): void;
}

const headers = { "X-Client-Mode": "METAVERSE" };

export async function createConversation(title: string, signal: AbortSignal) {
  const { data } = await request<Conversation>("/api/v1/agent/conversations", { ...jsonBody({ title }), headers, signal });
  return data.id;
}

export async function sendMessage(conversation: string, content: string, listener: Listener, signal: AbortSignal) {
  let finished = false;
  await stream(`/api/v1/agent/conversations/${conversation}/messages`, { ...jsonBody({ content }), headers, signal }, (name, data) => {
    if (name === "delta") listener.text((data as AgentDelta).text);
    else if (name === "tool_call") listener.tool((data as AgentToolCall).tool_name);
    else if (name === "done") finished = true;
    else if (name === "error") throw new Error((data as AgentStreamError).message);
  });
  if (!finished) throw new Error("stream ended without done");
}
