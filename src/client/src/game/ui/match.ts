export function matches(word: string, names: readonly string[]) {
  const wanted = word.trim().toLowerCase();
  return names.some((name) => name.toLowerCase().includes(wanted));
}
