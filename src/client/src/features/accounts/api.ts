import type {
  AccountCreate,
  AuthUser,
  CodeIssued,
  PasswordReset,
  SessionCreate,
  VerificationStatus,
  VerificationStatusRequest,
} from "@shared/types/contracts";
import { alone, jsonBody, request } from "@/shared/api/request";

export const requestSignupCode = () => request<CodeIssued>("/api/v1/auth/signup-codes", jsonBody({}));

export const fetchVerificationStatus = (body: VerificationStatusRequest) =>
  request<VerificationStatus>("/api/v1/auth/verification-status", jsonBody(body));

export const createAccount = (body: AccountCreate) => request<AuthUser>("/api/v1/auth/accounts", jsonBody(body));

export const createSession = (body: SessionCreate) => alone(() => request<AuthUser>("/api/v1/auth/sessions", jsonBody(body)));

export const requestPasswordResetCode = () =>
  request<CodeIssued>("/api/v1/auth/password-reset-codes", jsonBody({}));

export const resetPassword = (body: PasswordReset) => request<null>("/api/v1/auth/password-resets", jsonBody(body));
