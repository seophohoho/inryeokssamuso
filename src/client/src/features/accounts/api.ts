import type {
  AccountCreate,
  AuthUser,
  CodeIssued,
  CodeRequest,
  PasswordReset,
  SessionCreate,
} from "@shared/types/contracts";
import { jsonBody, request } from "@/shared/api/request";

export const requestSignupCode = (body: CodeRequest) => request<CodeIssued>("/api/v1/auth/signup-codes", jsonBody(body));

export const createAccount = (body: AccountCreate) => request<AuthUser>("/api/v1/auth/accounts", jsonBody(body));

export const createSession = (body: SessionCreate) => request<AuthUser>("/api/v1/auth/sessions", jsonBody(body));

export const requestPasswordResetCode = (body: CodeRequest) =>
  request<CodeIssued>("/api/v1/auth/password-reset-codes", jsonBody(body));

export const resetPassword = (body: PasswordReset) => request<null>("/api/v1/auth/password-resets", jsonBody(body));
