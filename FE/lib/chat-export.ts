import type { ChatMessage, ChatSource } from "@/types/api";

/** Same citation form the answer renderer recognises: [file.pdf, page 3]. */
const citationPattern = /\[([^\]\n]+?\.(?:pdf|md|markdown))(?:,\s*page\s*(\d+))?\]/gi;
/** Model answers sometimes name prompt slots ("Evidence 2", "Evidence 1, 4 and 5"), which follow source order. */
const evidencePattern = /\bEvidence\s+(\d+(?:\s*(?:,|and|và|&)\s*\d+)*)/g;
const EXCERPT_MAX_LENGTH = 420;
/** Text that opens in lower case or with punctuation starts in the middle of a sentence. */
const midSentenceStart = /^[\p{Ll},;:.)\]–-]/u;
const genericFilename = /^(?:original|document|file|upload(?:ed)?|untitled|download)[-_ ]?\d*\.(?:pdf|md|markdown)$/i;
const stopwords = new Set([
  "about", "also", "been", "between", "both", "but", "could", "does", "each", "from", "have", "into", "more", "most",
  "only", "other", "over", "page", "same", "should", "some", "such", "than", "that", "their", "them", "then", "there",
  "these", "they", "this", "those", "using", "very", "were", "what", "when", "where", "which", "while", "will", "with",
  "would", "your"
]);

export type ReferenceKind = "text" | "table" | "bibliography";

export type ExportReference = {
  number: number;
  documentTitle: string;
  filename?: string;
  pageNumber?: number;
  /** Readable passage chosen from the evidence text, focused on the answer that used it. */
  excerpt?: string;
  kind: ReferenceKind;
  cited: boolean;
  /** The excerpt comes from the cited page because the exact text given to the model was not recorded. */
  reconstructed: boolean;
};

export type ReferenceGroup = {
  documentTitle: string;
  filename?: string;
  references: ExportReference[];
};

/** An image attached to a question. Images are not stored on the server; only the open chat page holds them. */
export type ExportImage = { name: string; contentType: string; data: string };

/** Attached images keyed by the id of the saved answer to the question they were sent with. */
export type ImagesByAnswer = Record<number, ExportImage[]>;

export type ExportTurn = {
  question?: string;
  questionAt?: string;
  images: ExportImage[];
  /** Answer markdown with inline citations rewritten to reference numbers. */
  answer: string;
  answerAt?: string;
  cited: number[];
  retrieved: number[];
};

export type ChatExport = {
  title: string;
  exportedAt: string;
  documents: string[];
  turns: ExportTurn[];
  references: ExportReference[];
  citedGroups: ReferenceGroup[];
  otherGroups: ReferenceGroup[];
};

export const RECONSTRUCTED_NOTE =
  "† Passage reconstructed from the cited page; the exact text given to the model was not recorded for this answer.";

type Entry = { key: string; source: ChatSource; order: number; focus: string; cited: boolean; citedOrder: number };
type RawTurn = { question?: ChatMessage; answer?: ChatMessage; keys: string[] };

export function buildChatExport(
  title: string,
  messages: ChatMessage[],
  imagesByAnswer: ImagesByAnswer = {},
  exportedAt = new Date()
): ChatExport {
  const entries = new Map<string, Entry>();
  const rawTurns: RawTurn[] = [];
  let pending: ChatMessage | undefined;
  let citationCounter = 0;

  for (const message of messages) {
    if (message.role === "USER") {
      if (pending) rawTurns.push({ question: pending, keys: [] });
      pending = message;
      continue;
    }
    const focus = `${pending?.content ?? ""}\n${message.content.replace(citationPattern, " ")}`;
    const keys: string[] = [];
    for (const source of message.sources ?? []) {
      const key = referenceKey(source);
      if (!entries.has(key)) entries.set(key, { key, source, order: entries.size, focus, cited: false, citedOrder: Infinity });
      if (!keys.includes(key)) keys.push(key);
    }
    for (const match of message.content.matchAll(citationPattern)) {
      for (const key of citedKeys(match[1], match[2], message.sources ?? [])) {
        const entry = entries.get(key)!;
        if (!entry.cited) {
          entry.cited = true;
          entry.citedOrder = citationCounter++;
          entry.focus = focus;
        }
      }
    }
    rawTurns.push({ question: pending, answer: message, keys });
    pending = undefined;
  }
  if (pending) rawTurns.push({ question: pending, keys: [] });

  // Cited passages are numbered first, in citation order; other retrieved context follows by document and page.
  const documentOrder = new Map<string, number>();
  [...entries.values()].forEach((entry) => {
    const title = documentTitle(entry.source);
    if (!documentOrder.has(title)) documentOrder.set(title, documentOrder.size);
  });
  const ordered = [
    ...[...entries.values()].filter((entry) => entry.cited).sort((a, b) => a.citedOrder - b.citedOrder),
    ...[...entries.values()].filter((entry) => !entry.cited).sort((a, b) =>
      (documentOrder.get(documentTitle(a.source))! - documentOrder.get(documentTitle(b.source))!)
      || ((a.source.pageNumber ?? 0) - (b.source.pageNumber ?? 0))
      || (a.order - b.order))
  ];
  const numberByKey = new Map(ordered.map((entry, index) => [entry.key, index + 1]));
  const references = ordered.map((entry, index) => toReference(entry, index + 1));

  const turns = rawTurns.map((turn): ExportTurn => {
    const sources = turn.answer?.sources ?? [];
    const numbers = turn.keys.map((key) => numberByKey.get(key)!).sort((a, b) => a - b);
    const answer = (turn.answer?.content ?? "")
      .replace(citationPattern, (_match, name: string, page?: string) => {
        const cited = [...new Set(citedKeys(name, page, sources).map((key) => numberByKey.get(key)!))].sort((a, b) => a - b);
        // A cited location without a recorded source stays readable instead of receiving an invented number.
        return cited.length ? `[${cited.join(", ")}]` : `(${name.trim()}${page ? `, page ${page}` : ""})`;
      })
      .replace(evidencePattern, (match, list: string) => {
        const slots = list.match(/\d+/g)!.map((slot) => sources[Number(slot) - 1]);
        if (slots.some((source) => !source)) return match;
        return formatNumbers([...new Set(slots.map((source) => numberByKey.get(referenceKey(source))!))].sort((a, b) => a - b));
      });
    const citedHere = new Set(turn.answer ? [...turn.answer.content.matchAll(citationPattern)]
      .flatMap((match) => citedKeys(match[1], match[2], sources).map((key) => numberByKey.get(key)!)) : []);
    return {
      question: turn.question?.content,
      questionAt: turn.question?.createdAt,
      images: (turn.answer && imagesByAnswer[turn.answer.id]) || [],
      answer,
      answerAt: turn.answer?.createdAt,
      cited: numbers.filter((number) => citedHere.has(number)),
      retrieved: numbers.filter((number) => !citedHere.has(number))
    };
  });

  return {
    title: title.trim() || "Conversation",
    exportedAt: exportedAt.toISOString(),
    documents: [...documentOrder.keys()],
    turns,
    references,
    citedGroups: groupByDocument(references.filter((reference) => reference.cited)),
    otherGroups: groupByDocument(references.filter((reference) => !reference.cited))
  };
}

export function chatExportToMarkdown(data: ChatExport): string {
  const lines: string[] = [`# ${data.title}`, ""];
  lines.push(`- Exported: ${formatTimestamp(data.exportedAt)}`);
  lines.push(`- Questions: ${data.turns.length}`);
  lines.push(`- Documents referenced: ${data.documents.length ? data.documents.join("; ") : "none"}`);
  lines.push("", "---", "");

  data.turns.forEach((turn, index) => {
    lines.push(`## Question ${index + 1}`, "");
    if (turn.question) lines.push(...turn.question.trim().split(/\r?\n/).map((line) => `> ${line}`), "");
    // Embedded as data URLs so that the Markdown file stays self-contained.
    for (const image of turn.images) lines.push(`![${image.name.replace(/[[\]\\]/g, " ")}](${imageDataUrl(image)})`, "");
    lines.push(`**Answer**${turn.answerAt ? ` (${formatTimestamp(turn.answerAt)})` : ""}`, "");
    lines.push(turn.answer.trim() || "_No answer was recorded._", "");
    const sourcesLine = turnSourcesLine(turn);
    if (sourcesLine) lines.push(`*${sourcesLine}*`, "");
  });

  lines.push("## References", "");
  if (!data.references.length) lines.push("_No document sources were recorded for this conversation._", "");
  if (data.citedGroups.length) {
    lines.push("### Cited in the answers", "");
    pushGroups(lines, data.citedGroups);
  }
  if (data.otherGroups.length) {
    lines.push("### Other retrieved context (not cited)", "");
    lines.push("_These passages were supplied to the model but are not cited in any answer._", "");
    pushGroups(lines, data.otherGroups);
  }
  if (data.references.some((reference) => reference.reconstructed)) lines.push(`_${RECONSTRUCTED_NOTE}_`, "");
  return `${lines.join("\n").trimEnd()}\n`;
}

export function imageDataUrl(image: ExportImage): string {
  return `data:${image.contentType};base64,${image.data}`;
}

const SHARED_IMAGES_KEY = "__dqasExportImages";
type SharedImages = { sessionId: number; images: ImagesByAnswer };

/** Publishes the chat page's attached images so that the print view it opens can read them. */
export function shareExportImages(sessionId: number, images: ImagesByAnswer | null) {
  const target = window as unknown as Record<string, SharedImages | undefined>;
  if (images) target[SHARED_IMAGES_KEY] = { sessionId, images };
  else delete target[SHARED_IMAGES_KEY];
}

/** Images held by the chat page that opened this window; empty when it was opened another way or has closed. */
export function openerExportImages(sessionId: number): ImagesByAnswer {
  try {
    const shared = (window.opener as Record<string, SharedImages | undefined> | null)?.[SHARED_IMAGES_KEY];
    return shared && shared.sessionId === sessionId ? shared.images : {};
  } catch {
    return {};
  }
}

export function turnSourcesLine(turn: ExportTurn): string {
  const parts: string[] = [];
  if (turn.cited.length) parts.push(`Cited: ${formatNumbers(turn.cited)}`);
  if (turn.retrieved.length) parts.push(`Also retrieved, not cited: ${formatNumbers(turn.retrieved)}`);
  return parts.join(" · ");
}

export function groupHeading(group: ReferenceGroup): string {
  return group.filename ? `${group.documentTitle} (${group.filename})` : group.documentTitle;
}

export function referenceLocation(reference: ExportReference): string {
  const page = reference.pageNumber ? `Page ${reference.pageNumber}` : "Page not recorded";
  const kind = reference.kind === "table"
    ? " · table text (layout lost in text extraction)"
    : reference.kind === "bibliography" ? " · bibliography entries" : "";
  return `${page}${kind}${reference.reconstructed ? " †" : ""}`;
}

export function exportFileName(title: string, extension: string, at = new Date()): string {
  const slug = title
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .replace(/[^A-Za-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60)
    .replace(/-+$/g, "")
    .toLowerCase() || "chat";
  const pad = (value: number) => String(value).padStart(2, "0");
  const stamp = `${at.getFullYear()}${pad(at.getMonth() + 1)}${pad(at.getDate())}-${pad(at.getHours())}${pad(at.getMinutes())}`;
  return `${slug}-${stamp}.${extension}`;
}

export function formatTimestamp(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const pad = (part: number) => String(part).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function bestSentences(sentences: { text: string; offset: number }[], terms: Set<string>, maxLength: number) {
  let best = { start: 0, end: 0, score: -1, length: Infinity };
  for (let start = 0; start < sentences.length; start++) {
    let length = 0;
    const seen = new Set<string>();
    for (let end = start; end < sentences.length; end++) {
      length += sentences[end].text.length + 1;
      if (length > maxLength && end > start) break;
      termsIn(sentences[end].text).forEach((term) => { if (terms.has(term)) seen.add(term); });
      // Most matching terms wins; among equals, the tightest passage avoids unrelated neighbouring text.
      if (seen.size > best.score || (seen.size > 0 && seen.size === best.score && length < best.length)) {
        best = { start, end, score: seen.size, length };
      }
    }
  }
  return best;
}

/** Cleans PDF-extracted text and picks the passage that best matches the question and answer. */
export function focusedExcerpt(text: string, focus: string, maxLength = EXCERPT_MAX_LENGTH): string | undefined {
  const clean = cleanExtractedText(text);
  if (!clean) return undefined;
  const sentences = splitSentences(clean);
  const best = bestSentences(sentences, focusTerms(focus), maxLength);
  // Give a short matching sentence (or a passage with no matching terms) enough surrounding context to read.
  const spanLength = () => sentences[best.end].offset + sentences[best.end].text.length - sentences[best.start].offset;
  while (best.end + 1 < sentences.length
    && (best.score === 0 || spanLength() < maxLength / 2)
    && sentences[best.end + 1].offset + sentences[best.end + 1].text.length - sentences[best.start].offset <= maxLength) {
    best.end++;
  }
  // Drop a leading fragment left by a text window that starts mid-sentence when the passage has more to show.
  if (best.start === 0 && best.end > 0 && midSentenceStart.test(clean)) best.start = 1;
  const first = sentences[best.start];
  const last = sentences[best.end];
  let passage = clean.slice(first.offset, last.offset + last.text.length);
  // Stored chunks can end mid-word, so a passage without closing punctuation is marked as cut.
  let truncatedEnd = last.offset + last.text.length < clean.length || !/[.!?)\]”"']$/.test(clean);
  if (passage.length > maxLength) {
    passage = cutAtWord(passage, maxLength);
    truncatedEnd = true;
  }
  const truncatedStart = first.offset > 0 || midSentenceStart.test(clean);
  return `${truncatedStart ? "…" : ""}${passage.trim()}${truncatedEnd ? "…" : ""}`;
}

export function cleanExtractedText(text: string): string {
  return text
    .replace(/\r\n?/g, "\n")
    // Words split across lines by a hyphen: "seg-\nmented" or, after whitespace compaction, "seg- mented".
    .replace(/(\p{Ll})-\s+(\p{Ll})/gu, "$1$2")
    .replace(/\s+/g, " ")
    .trim();
}

export function classifyPassage(text: string): ReferenceKind {
  const years = text.match(/\b(?:19|20)\d{2}[a-z]?\.\s/g)?.length ?? 0;
  if (years >= 2 && /et al\.|In Proceedings|arXiv|Transactions|In [A-Z]{3,}/.test(text)) return "bibliography";
  const venues = text.match(/\bpages \d+\s*[–-]\s*\d+|Association for Computational Linguistics|Proceedings of|In Advances in/g)?.length ?? 0;
  if (years >= 1 && venues >= 2) return "bibliography";
  const tokens = text.split(/\s+/).filter(Boolean);
  const words = tokens.filter((token) => /^[\p{L}][\p{L}'’-]{2,}[.,;:]?$/u.test(token)).length;
  const marks = text.match(/[✓✗×✔✘]/g)?.length ?? 0;
  if (marks >= 4 || (tokens.length >= 12 && words / tokens.length < 0.45)) return "table";
  return "text";
}

function toReference(entry: Entry, number: number): ExportReference {
  const raw = entry.source.context?.trim() || entry.source.quote?.trim() || "";
  const excerpt = raw ? focusedExcerpt(raw, entry.focus) : undefined;
  const filename = entry.source.originalFilename?.trim();
  const title = documentTitle(entry.source);
  return {
    number,
    documentTitle: title,
    filename: filename && filename !== title && !genericFilename.test(filename) ? filename : undefined,
    pageNumber: entry.source.pageNumber ?? undefined,
    excerpt,
    // Classify the passage shown, not the whole page it was taken from.
    kind: excerpt ? classifyPassage(excerpt.replace(/…/g, "")) : "text",
    cited: entry.cited,
    reconstructed: Boolean(excerpt) && !entry.source.exactContext
  };
}

function groupByDocument(references: ExportReference[]): ReferenceGroup[] {
  const groups = new Map<string, ReferenceGroup>();
  for (const reference of references) {
    const group = groups.get(reference.documentTitle)
      ?? { documentTitle: reference.documentTitle, filename: reference.filename, references: [] };
    group.references.push(reference);
    groups.set(reference.documentTitle, group);
  }
  return [...groups.values()];
}

function pushGroups(lines: string[], groups: ReferenceGroup[]) {
  for (const group of groups) {
    lines.push(`**${groupHeading(group)}**`, "");
    for (const reference of group.references) {
      lines.push(`- **[${reference.number}]** ${referenceLocation(reference)}`);
      if (reference.excerpt) lines.push(`  > ${reference.excerpt}`);
    }
    lines.push("");
  }
}

function formatNumbers(numbers: number[]): string {
  const ranges: string[] = [];
  for (let index = 0; index < numbers.length; index++) {
    let end = index;
    while (end + 1 < numbers.length && numbers[end + 1] === numbers[end] + 1) end++;
    ranges.push(end - index >= 2 ? `[${numbers[index]}]–[${numbers[end]}]` : numbers.slice(index, end + 1).map((n) => `[${n}]`).join(", "));
    index = end;
  }
  return ranges.join(", ");
}

function documentTitle(source: ChatSource): string {
  return source.documentTitle?.trim() || source.originalFilename?.trim() || "Untitled document";
}

function referenceKey(source: ChatSource): string {
  const document = source.documentId ?? source.originalFilename ?? source.documentTitle ?? "";
  const location = source.chunkId ?? cleanExtractedText(source.quote ?? "").slice(0, 200);
  return `${document}|${source.pageNumber ?? ""}|${location}`;
}

function citedKeys(name: string, page: string | undefined, sources: ChatSource[]): string[] {
  const cited = name.trim().toLocaleLowerCase();
  return sources
    .filter((source) =>
      (source.originalFilename?.trim().toLocaleLowerCase() === cited || source.documentTitle?.trim().toLocaleLowerCase() === cited)
      && (!page || source.pageNumber === Number(page)))
    .map(referenceKey);
}

function focusTerms(text: string): Set<string> {
  return new Set(termsIn(text));
}

function termsIn(text: string): string[] {
  return (text.toLowerCase().match(/[\p{L}\p{N}][\p{L}\p{N}-]*/gu) ?? [])
    .filter((term) => (/\d/.test(term) ? term.length >= 2 : term.length >= 4 && /[a-z]/.test(term)) && !stopwords.has(term));
}

function splitSentences(text: string): { text: string; offset: number }[] {
  const sentences: { text: string; offset: number }[] = [];
  // Also split before numbered headings such as "2 Related Work" or "5.2 Compared Methods".
  const boundary = /(?<=[.!?:])\s+(?=[A-Z“"(\[•]|\d+(?:\.\d+)*\s+[A-Z])/g;
  let offset = 0;
  for (const match of text.matchAll(boundary)) {
    sentences.push({ text: text.slice(offset, match.index), offset });
    offset = match.index! + match[0].length;
  }
  sentences.push({ text: text.slice(offset), offset });
  return sentences.filter((sentence) => sentence.text.trim());
}

function cutAtWord(text: string, maxLength: number): string {
  const slice = text.slice(0, maxLength);
  const space = slice.lastIndexOf(" ");
  return space > maxLength * 0.6 ? slice.slice(0, space) : slice;
}
