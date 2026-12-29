/**
 * Locates a stored passage among the text items pdf.js extracts from a page.
 *
 * Stored chunk text and pdf.js text differ in whitespace, line-break hyphenation, ligatures and punctuation, so both
 * are reduced to letters and digits and matched as long shared runs rather than as one exact string.
 */
const MIN_RUN = 20;
const SKIP = 4;

function normalize(text: string): string {
  return text.normalize("NFKC").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
}

/** Indices of the page text items that belong to the passage; empty when it cannot be found on the page. */
export function locatePassage(items: string[], passage: string): number[] {
  let page = "";
  const owner: number[] = [];
  items.forEach((item, index) => {
    const text = normalize(item);
    page += text;
    for (let i = 0; i < text.length; i++) owner.push(index);
  });
  const target = normalize(passage);
  if (!page || !target) return [];

  const matched = new Set<number>();
  const mark = (start: number, length: number) => {
    for (let i = start; i < start + length; i++) matched.add(owner[i]);
  };
  if (target.length < MIN_RUN) {
    const position = page.indexOf(target);
    if (position >= 0) mark(position, target.length);
    return [...matched].sort((a, b) => a - b);
  }

  let cursor = 0;
  let from = 0;
  while (cursor + MIN_RUN <= target.length) {
    // Prefer the continuation of the previous run so repeated phrases elsewhere on the page are not picked.
    let position = page.indexOf(target.slice(cursor, cursor + MIN_RUN), from);
    if (position < 0) position = page.indexOf(target.slice(cursor, cursor + MIN_RUN));
    if (position < 0) {
      cursor += SKIP;
      continue;
    }
    let length = MIN_RUN;
    while (cursor + length < target.length && position + length < page.length && target[cursor + length] === page[position + length]) {
      length++;
    }
    mark(position, length);
    cursor += length;
    from = position + length;
  }
  return [...matched].sort((a, b) => a - b);
}
