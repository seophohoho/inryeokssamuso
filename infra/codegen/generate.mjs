import { mkdir, readdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { compile } from "json-schema-to-typescript";

const shared = fileURLToPath(new URL("../../src/shared/", import.meta.url));
const schemaDir = join(shared, "schemas");
const renamed = { date: "DateString", error: "ErrorBody" };
const defs = {};
const origin = {};

function localizeRefs(node) {
  if (Array.isArray(node)) return node.map(localizeRefs);
  if (node === null || typeof node !== "object") return node;
  return Object.fromEntries(
    Object.entries(node).map(([key, value]) => [
      key,
      key === "$ref" ? `#/$defs/${value.split("#/$defs/")[1]}` : localizeRefs(value),
    ]),
  );
}

const files = (await readdir(schemaDir, { recursive: true })).filter((file) => file.endsWith(".json")).sort();

for (const file of files) {
  const schema = JSON.parse(await readFile(join(schemaDir, file), "utf8"));
  for (const [name, definition] of Object.entries(schema.$defs)) {
    if (name in defs) throw new Error(`중복된 정의 이름: ${name} (${origin[name]}, ${file})`);
    origin[name] = file;
    const localized = localizeRefs(definition);
    defs[name] = name in renamed ? { ...localized, title: renamed[name] } : localized;
  }
}

const output = await compile({ type: "object", additionalProperties: false, $defs: defs }, "ContractRoot", {
  additionalProperties: false,
  bannerComment: "",
  ignoreMinAndMaxItems: true,
  unreachableDefinitions: true,
});

const types = output
  .replace(/[ \t]*\/\*\*[\s\S]*?\*\/\n/g, "")
  .replace(/export interface ContractRoot \{\s*\}\n/, "");

await mkdir(join(shared, "types"), { recursive: true });
await writeFile(join(shared, "types", "contracts.d.ts"), types);
