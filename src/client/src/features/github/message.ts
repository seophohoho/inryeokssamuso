export const GITHUB_AUTH_MESSAGE = "github-authorization";

export interface GithubAuthMessage {
  type: typeof GITHUB_AUTH_MESSAGE;
  failure: string | null;
}
