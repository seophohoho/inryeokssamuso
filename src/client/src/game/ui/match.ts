export const plain = (words: string) => words.toLowerCase().replace(/[ \t.\-_']/g, "");

export function matches(word: string, names: readonly string[]) {
  const wanted = plain(word);
  return names.some((name) => plain(name).includes(wanted));
}
