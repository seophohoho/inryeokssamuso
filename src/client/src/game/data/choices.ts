import base from "@shared/config/choices.json";
import type { Technology } from "@shared/types/contracts";
import { fetchChoices, fetchTechnologies } from "./server";

export interface AllChoices {
  roles: string[];
  domains: string[];
  technologies: Technology[];
}

function merge(names: string[], saved: string[]) {
  const others = new Set(saved.filter((name) => !names.includes(name)));
  return [...names, ...[...others].sort((a, b) => a.localeCompare(b, "ko"))];
}

export async function loadChoices(): Promise<AllChoices> {
  const [{ post_roles, student_roles, interest_domains }, technologies] = await Promise.all([fetchChoices(), fetchTechnologies()]);
  return {
    roles: merge(base.roles, [...post_roles, ...student_roles]),
    domains: merge(base.interest_domains, interest_domains),
    technologies,
  };
}
