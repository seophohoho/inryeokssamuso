import type { Room } from "@colyseus/core";
import type { ChatCreateResult, ChatSend } from "../../../../shared/types/contracts.js";
import { realtimeConfig } from "../../config.js";
import { callDjango } from "../../shared/djangoClient.js";
import { recordError } from "../../shared/errorLog.js";
import { tell, type Member } from "../world/member.js";

const lastSent = new Map<string, number>();

export class Chat {
  private queue: Promise<void> = Promise.resolve();

  constructor(
    private room: Room,
    private channelNo: number,
  ) {}

  send(member: Member, message: ChatSend | null) {
    const id = message?.client_message_id;
    if (typeof id !== "string" || id.length > 50) return;
    const content = typeof message!.content === "string" ? message!.content.trim() : "";
    const length = [...content].length;
    if (!length || length > realtimeConfig.chat_max_length || content.includes("\0")) {
      return tell(member, "chat_failed", { client_message_id: id, code: "INVALID_CONTENT" });
    }
    const now = Date.now();
    if (now - (lastSent.get(member.userId) ?? 0) < realtimeConfig.chat_min_interval_ms) {
      return tell(member, "chat_failed", { client_message_id: id, code: "TOO_FAST" });
    }
    lastSent.set(member.userId, now);
    setTimeout(() => lastSent.get(member.userId) === now && lastSent.delete(member.userId), realtimeConfig.chat_min_interval_ms).unref();
    const chat = { channel_no: this.channelNo, content, sent_at: new Date(now).toISOString() };
    const sender = { user_id: member.userId, nickname: member.player.nickname };
    this.queue = this.queue.then(async () => {
      try {
        const saved = await callDjango<ChatCreateResult>("POST", "/chat-messages", { ...chat, sender_id: sender.user_id });
        this.room.broadcast("chat_message", { ...chat, id: saved.id, sender });
      } catch (error) {
        recordError("채팅 저장 실패", error, sender.user_id);
        tell(member, "chat_failed", { client_message_id: id, code: "SAVE_FAILED" });
      }
    });
  }
}
