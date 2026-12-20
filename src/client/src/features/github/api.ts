import type { GithubAuthorization, GithubOauthCallback } from "@shared/types/contracts";
import { jsonBody, request } from "@/shared/api/request";

export const finishGithubAuthorization = (value: GithubOauthCallback) =>
  request<GithubAuthorization>("/api/v1/me/github/oauth/callback", jsonBody(value));
