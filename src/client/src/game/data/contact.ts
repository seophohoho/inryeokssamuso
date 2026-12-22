import type { ContactResult } from "@shared/types/contracts";

export const contactWords = ({ receipt_status }: ContactResult) =>
  receipt_status === "SENT"
    ? "보냈습니다. 내 Mattermost에도 확인 메시지를 보냈습니다."
    : "상대에게 보냈습니다. 내게 오는 확인 메시지는 보내지 못했습니다.";
