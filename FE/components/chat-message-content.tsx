import ReactMarkdown, { type Components } from "react-markdown";
import rehypeKatex from "rehype-katex";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import type { ChatSource } from "@/types/api";

const citationPattern = /\[([^\]\n]+?\.(?:pdf|md|markdown)(?:,\s*page\s*\d+)?)\]/gi;
const protectedMathPattern = /(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$)/g;
const bracedSetPattern = /\\\{[^}\n]{1,220}\\\}/g;
const assignmentPattern =
  /(^|[\s:])([A-Za-z][A-Za-z0-9_{}\\^]*(?:\([^)\n]*\))?\s*=\s*(?=[^.\n]{0,260}(?:\\|_|[A-Za-z]\())(?:\\text\{[^}]+\}|\\[A-Za-z]+|[A-Za-z0-9_{}()[\]+\-*/\\\s.]){1,260}?)(?=\s+(?:và|sau|thì|là|\.|,|\[)|$)/g;
const functionPattern = /\\(?:psi|theta|sigma|Sigma|arg|max|text)\{?[^,\.;\]\n]{0,180}/g;

/** Opens the page behind a citation; every recorded source at the cited location is passed. */
export type OpenSourceHandler = (sources: ChatSource[]) => void;

function markdownComponents(sources: ChatSource[], onOpenSource?: OpenSourceHandler) {
  return {
  p({ children }) {
    return <p className="break-words leading-7">{children}</p>;
  },
  h3({ children }) {
    return <h3 className="border-l-2 border-primary pl-3 text-sm font-semibold leading-6 text-primary">{children}</h3>;
  },
  ul({ children }) {
    return <ul className="ml-4 list-disc space-y-2 border-l border-border pl-4">{children}</ul>;
  },
  ol({ children, start }) {
    return <ol start={start} className="ml-4 list-decimal space-y-2 pl-5">{children}</ol>;
  },
  li({ children }) {
    return <li className="pl-1 leading-7 marker:text-primary">{children}</li>;
  },
  strong({ children }) {
    return <strong className="font-semibold text-foreground">{children}</strong>;
  },
  a({ href, children }) {
    if (href?.startsWith("#citation-")) {
      const citation = resolveCitation(String(children ?? ""), sources);
      const chipClass = "mx-1 inline-flex max-w-full items-center rounded border border-border bg-muted px-1.5 py-0.5 text-[11px] font-medium leading-4 text-muted-foreground align-baseline";
      if (onOpenSource && citation.sources.length) {
        return (
          <button
            type="button"
            className={`${chipClass} cursor-pointer hover:border-primary hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring`}
            onClick={() => onOpenSource(citation.sources)}
            title="Show the cited page"
          >
            {citation.label}
          </button>
        );
      }
      return <span className={chipClass}>{citation.label}</span>;
    }

    return (
      <a href={href} className="text-primary underline underline-offset-2">
        {children}
      </a>
    );
  },
  code({ children }) {
    return <code className="rounded bg-muted px-1 py-0.5 font-mono text-[0.92em] text-foreground">{children}</code>;
  },
  } satisfies Components;
}

export default function ChatMessageContent({
  content,
  sources = [],
  onOpenSource
}: {
  content: string;
  sources?: ChatSource[];
  onOpenSource?: OpenSourceHandler;
}) {
  return (
    <div className="chat-message-markdown space-y-4 text-sm leading-7 text-foreground [&_.katex-display]:my-3 [&_.katex-display]:overflow-x-auto [&_.katex]:text-[1.04em]">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[rehypeKatex]} components={markdownComponents(sources, onOpenSource)}>
        {prepareMarkdown(content)}
      </ReactMarkdown>
    </div>
  );
}

/** Sources reached by the answer's own citations: the same pages its citation chips open. */
export function citedSources(content: string, sources: ChatSource[]): ChatSource[] {
  const cited = new Set<ChatSource>();
  for (const match of content.matchAll(citationPattern)) {
    resolveCitation(match[1], sources).sources.forEach((source) => cited.add(source));
  }
  return [...cited];
}

function resolveCitation(label: string, sources: ChatSource[]): { label: string; sources: ChatSource[] } {
  const match = label.match(/^(.*?)(,\s*page\s*\d+)?$/i);
  if (!match) return { label, sources: [] };

  const citedName = match[1].trim().toLocaleLowerCase();
  const citedPage = Number(match[2]?.match(/\d+/)?.[0]);
  const named = sources.filter((item) =>
    item.originalFilename?.trim().toLocaleLowerCase() === citedName
    || item.documentTitle?.trim().toLocaleLowerCase() === citedName
  );
  // Different uploads can share a file name, so the cited page decides which document is meant.
  const onPage = match[2] ? named.filter((item) => item.pageNumber === citedPage) : [];
  const first = onPage[0] ?? named[0];
  const located = first ? named.filter((item) => item.documentId === first.documentId && item.pageNumber === first.pageNumber) : [];
  const displayName = first?.documentTitle?.trim();
  return { label: displayName ? `${displayName}${match[2] || ""}` : label, sources: located };
}

function prepareMarkdown(content: string): string {
  return content
    .replace(/\r\n/g, "\n")
    .split("\n")
    .map(formatHeadingLine)
    .join("\n")
    .split(protectedMathPattern)
    .map((part) => (part.startsWith("$") ? part : wrapLooseMath(part)))
    .join("")
    .replace(citationPattern, (_, label: string) => `[${label}](#citation-${encodeURIComponent(label)})`);
}

function formatHeadingLine(line: string): string {
  const trimmed = line.trim();
  const match = trimmed.match(/^\*\*(.+?)\*\*:?\s*$/);

  if (!match) return line;

  const heading = match[1].trim();
  if (/^\d+(?:\.\d+)*\.?\s+/.test(heading) || heading.length <= 80) {
    return `### ${heading}`;
  }

  return line;
}

function wrapLooseMath(text: string): string {
  return text
    .replace(bracedSetPattern, (formula) => inlineMath(formula))
    .replace(assignmentPattern, (match, prefix: string, formula: string) => `${prefix}${inlineMath(formula.trim())}`)
    .replace(functionPattern, (formula) => {
      const trimmed = formula.trim();
      if (!looksLikeMath(trimmed)) return formula;
      return inlineMath(trimmed);
    });
}

function inlineMath(formula: string): string {
  return `$${formula.replace(/\$/g, "")}$`;
}

function looksLikeMath(value: string): boolean {
  return /\\|_|=|\^|\{|\}/.test(value);
}
