import type { OnboardingInput, Profile, Technology } from "@shared/types/contracts";
import { request } from "@/shared/api/request";

export const fetchTechnologies = () => request<Technology[]>("/api/v1/technologies");

export const saveOnboarding = (body: OnboardingInput) =>
  request<Profile>("/api/v1/me/onboarding", { method: "PUT", body: JSON.stringify(body) });
