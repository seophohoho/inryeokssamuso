import { GITHUB_AUTH_MESSAGE, type GithubAuthMessage } from "@/features/github/message";
import { describeError } from "@/shared/api/errors";
import { fetchGithubAuthorization, startGithubAuthorization } from "./server";

const CHECK_EVERY = 500;

export type Authorized = { login: string | null; failure: string | null };

const failed = (failure: string): Authorized => ({ login: null, failure });

export async function authorizeGithub(): Promise<Authorized> {
  const popup = window.open("", GITHUB_AUTH_MESSAGE, "popup,width=600,height=720");
  if (!popup) return failed("팝업이 막혔습니다. 팝업을 허용한 뒤 다시 눌러 주세요.");
  popup.focus();
  try {
    popup.location.replace(await startGithubAuthorization());
    const failure = await finished(popup);
    if (failure) return failed(failure);
    const pending = await fetchGithubAuthorization();
    return pending ? { login: pending.login, failure: null } : failed("GitHub 인증을 마치지 않았습니다.");
  } catch (error) {
    popup.close();
    return failed(describeError(error).message);
  }
}

function finished(popup: Window) {
  return new Promise<string | null>((resolve) => {
    const done = (failure: string | null) => {
      window.clearInterval(timer);
      window.removeEventListener("message", heard);
      resolve(failure);
    };
    const heard = (event: MessageEvent<GithubAuthMessage>) => {
      if (event.origin === location.origin && event.data?.type === GITHUB_AUTH_MESSAGE) done(event.data.failure);
    };
    const timer = window.setInterval(() => popup.closed && done(null), CHECK_EVERY);
    window.addEventListener("message", heard);
  });
}
