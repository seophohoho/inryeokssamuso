import { ApiRequestError } from "./request";

export type ErrorView = {
  message: string;
  fields: Record<string, string[]>;
};

export function describeError(error: unknown): ErrorView {
  if (error instanceof ApiRequestError) {
    return { message: error.body.message, fields: error.body.fields ?? {} };
  }
  return { message: "서버에 연결할 수 없습니다. 잠시 뒤 다시 시도해 주세요.", fields: {} };
}

export function emptyError(): ErrorView {
  return { message: "", fields: {} };
}
