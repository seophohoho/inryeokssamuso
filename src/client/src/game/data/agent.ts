import type { AgentDelta, AgentMessage, AgentStreamError, AgentToolCall, AgentToolResult, Conversation, Recommendation, StudentSummary } from "@shared/types/contracts";
import { jsonBody, request, stream } from "@/shared/api/request";

export interface Listener {
  text(words: string): void;
  tool(name: string): void;
  recommended(id: string): void;
  found(students: StudentSummary[]): void;
}

const headers = { "X-Client-Mode": "METAVERSE" };

export async function createConversation(title: string, signal: AbortSignal) {
  const { data } = await request<Conversation>("/api/v1/agent/conversations", { ...jsonBody({ title }), headers, signal });
  return data.id;
}

export async function latestConversation(signal: AbortSignal) {
  const { data } = await request<{ items: Conversation[] }>("/api/v1/agent/conversations?page=1&size=1", { headers, signal });
  return data.items[0]?.id ?? null;
}

export async function loadMessages(conversation: string, signal: AbortSignal) {
  const { data } = await request<{ items: AgentMessage[] }>(`/api/v1/agent/conversations/${conversation}/messages?size=50`, { headers, signal });
  return [...data.items].reverse();
}

export async function recommendedStudents(id: string, signal: AbortSignal): Promise<StudentSummary[]> {
  const { data } = await request<Recommendation>(`/api/v1/recommendations/${id}`, { headers, signal });
  return data.kind === "TEAMMATE" ? data.items.map((item) => item.student) : [];
}

export async function sendMessage(conversation: string, content: string, listener: Listener, signal: AbortSignal) {
  let finished = false;
  await stream(`/api/v1/agent/conversations/${conversation}/messages`, { ...jsonBody({ content }), headers, signal }, (name, data) => {
    if (name === "delta") listener.text((data as AgentDelta).text);
    else if (name === "tool_call") listener.tool((data as AgentToolCall).tool_name);
    else if (name === "tool_result") {
      const { recommendation_id, students } = data as AgentToolResult;
      if (recommendation_id) listener.recommended(recommendation_id);
      if (students?.length) listener.found(students);
    }
    else if (name === "done") finished = true;
    else if (name === "error") throw new Error((data as AgentStreamError).message);
  });
  if (!finished) throw new Error("stream ended without done");
}
