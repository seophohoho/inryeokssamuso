const IDLE_LIMIT = 60 * 60 * 1000;
const STUDY_BEAT = 60 * 1000;
const LAST_ACTIVE = "activity.last";
const CONVERSATION = "agent.conversation";
const INPUTS = ["pointerdown", "keydown", "wheel"];

function touch() {
  const now = Date.now();
  if (now - Number(localStorage.getItem(LAST_ACTIVE)) >= IDLE_LIMIT) localStorage.removeItem(CONVERSATION);
  localStorage.setItem(LAST_ACTIVE, String(now));
}

export const keptConversation = () => localStorage.getItem(CONVERSATION);

export const keepConversation = (id: string) => localStorage.setItem(CONVERSATION, id);

export function watchActivity(studying: () => boolean) {
  const options = { capture: true, passive: true };
  INPUTS.forEach((input) => window.addEventListener(input, touch, options));
  const beat = window.setInterval(() => {
    if (studying()) touch();
  }, STUDY_BEAT);
  return () => {
    INPUTS.forEach((input) => window.removeEventListener(input, touch, options));
    window.clearInterval(beat);
  };
}
