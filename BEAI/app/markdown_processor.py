from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable


_FENCE_PATTERN = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
_HEADING_PATTERN = re.compile(r"^([ \t]{0,3}#{1,6}[ \t]+)(.*?)([ \t]+#+[ \t]*)?$")
_LIST_PATTERN = re.compile(
    r"^([ \t]*(?:[-+*]|\d+[.)])[ \t]+(?:\[[ xX]\][ \t]+)?)(.*)$"
)
_QUOTE_PATTERN = re.compile(
    r"^([ \t]*(?:>[ \t]*)+(?:(?:[-+*]|\d+[.)])[ \t]+(?:\[[ xX]\][ \t]+)?)?)(.*)$"
)
_FOOTNOTE_PATTERN = re.compile(r"^([ \t]*\[\^[^\]]+\]:[ \t]*)(.*)$")
_LINK_DEFINITION_PATTERN = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:[ \t]*\S+")
_SETEXT_HEADING_PATTERN = re.compile(r"^[ \t]{0,3}(?:=+|-+)[ \t]*$")
_THEMATIC_BREAK_PATTERN = re.compile(
    r"^[ \t]{0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$"
)
_TABLE_SEPARATOR_CELL_PATTERN = re.compile(r"^:?-{3,}:?$")
_PROTECTED_INLINE_PATTERN = re.compile(
    r"(`+[^`\n]*`+"
    r"|\$\$.*?\$\$"
    r"|\$[^$\n]+\$"
    r"|(?<=\])\([^)\n]+\)"
    r"|(?<=\])\[[^\]\n]*\]"
    r"|<https?://[^>\s]+>"
    r"|</?[A-Za-z][^>\n]*>"
    r"|https?://[^\s<>)\]]+"
    r"|[*_~]{1,2})"
)
_PLACEHOLDER_PATTERN = re.compile(r"⟪DQAS_MD_(\d{4})⟫")


@dataclass(frozen=True)
class MarkdownTranslationStats:
    sections: int
    tables: int
    translated_fragments: int


@dataclass(frozen=True)
class _TranslationUnit:
    text: str
    table_cell: bool = False


def translate_markdown(
    source: str,
    translate: Callable[[str], str],
    max_workers: int = 4,
    max_fragment_chars: int = 4000,
) -> tuple[str, MarkdownTranslationStats]:
    """Translate Markdown text while keeping its block and inline syntax intact."""
    parts: list[str | _TranslationUnit] = []
    lines = source.splitlines(keepends=True)
    index = 0
    fence_marker: str | None = None
    in_front_matter = bool(lines and lines[0].rstrip("\r\n") == "---")
    in_html_comment = False
    sections = 0
    tables = 0

    while index < len(lines):
        line = lines[index]
        body, ending = _split_line_ending(line)
        stripped = body.strip()

        if in_front_matter:
            parts.append(line)
            if index > 0 and stripped in {"---", "..."}:
                in_front_matter = False
            index += 1
            continue

        fence_match = _FENCE_PATTERN.match(body)
        if fence_marker is not None:
            parts.append(line)
            if fence_match and fence_match.group(1).startswith(fence_marker[0]):
                fence_marker = None
            index += 1
            continue
        if fence_match:
            fence_marker = fence_match.group(1)
            parts.append(line)
            index += 1
            continue

        if in_html_comment:
            parts.append(line)
            if "-->" in body:
                in_html_comment = False
            index += 1
            continue
        if "<!--" in body:
            parts.append(line)
            in_html_comment = "-->" not in body.split("<!--", 1)[1]
            index += 1
            continue

        if index + 1 < len(lines):
            next_body, _ = _split_line_ending(lines[index + 1])
            if stripped and _SETEXT_HEADING_PATTERN.fullmatch(next_body):
                parts.extend(_text_with_outer_whitespace(body))
                parts.append(ending)
                parts.append(lines[index + 1])
                sections += 1
                index += 2
                continue

        if _starts_table(lines, index):
            table_end = index + 2
            while table_end < len(lines):
                candidate, _ = _split_line_ending(lines[table_end])
                if not candidate.strip() or not _has_unescaped_pipe(candidate):
                    break
                table_end += 1
            for table_index in range(index, table_end):
                table_body, table_ending = _split_line_ending(lines[table_index])
                if table_index == index + 1:
                    parts.append(lines[table_index])
                else:
                    parts.extend(_table_row_parts(table_body))
                    parts.append(table_ending)
            tables += 1
            index = table_end
            continue

        if not stripped or body.startswith(("    ", "\t")):
            parts.append(line)
            index += 1
            continue

        if _LINK_DEFINITION_PATTERN.match(body) or _THEMATIC_BREAK_PATTERN.match(body):
            parts.append(line)
            index += 1
            continue

        match = _HEADING_PATTERN.match(body)
        if match:
            parts.append(match.group(1))
            parts.append(_TranslationUnit(match.group(2)))
            parts.append(match.group(3) or "")
            parts.append(ending)
            sections += 1
            index += 1
            continue

        match = _LIST_PATTERN.match(body) or _QUOTE_PATTERN.match(body) or _FOOTNOTE_PATTERN.match(body)
        if match:
            parts.append(match.group(1))
            parts.extend(_text_with_outer_whitespace(match.group(2)))
            parts.append(ending)
            index += 1
            continue

        parts.extend(_text_with_outer_whitespace(body))
        parts.append(ending)
        index += 1

    units = [part for part in parts if isinstance(part, _TranslationUnit)]
    unique_texts = list(dict.fromkeys(unit.text for unit in units if _contains_language_text(unit.text)))
    workers = max(1, min(int(max_workers or 1), 8))

    if workers == 1:
        translations = {
            text: _translate_inline_safely(text, translate, max_fragment_chars)
            for text in unique_texts
        }
    else:
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="markdown-translate") as executor:
            translated_values = executor.map(
                lambda text: _translate_inline_safely(text, translate, max_fragment_chars),
                unique_texts,
            )
            translations = dict(zip(unique_texts, translated_values))

    rendered: list[str] = []
    for part in parts:
        if isinstance(part, str):
            rendered.append(part)
            continue
        translated = translations.get(part.text, part.text)
        rendered.append(_single_line(translated, escape_pipes=part.table_cell))

    return "".join(rendered), MarkdownTranslationStats(
        sections=max(sections, 1 if source.strip() else 0),
        tables=tables,
        translated_fragments=len(unique_texts),
    )


def _starts_table(lines: list[str], index: int) -> bool:
    if index + 1 >= len(lines):
        return False
    header, _ = _split_line_ending(lines[index])
    separator, _ = _split_line_ending(lines[index + 1])
    if not _has_unescaped_pipe(header) or not _has_unescaped_pipe(separator):
        return False
    cells = _table_cells(separator)
    return len(cells) >= 2 and all(_TABLE_SEPARATOR_CELL_PATTERN.fullmatch(cell.strip()) for cell in cells)


def _table_cells(row: str) -> list[str]:
    parts, _ = _split_unescaped_pipes(row)
    if row.lstrip().startswith("|"):
        parts = parts[1:]
    if row.rstrip().endswith("|"):
        parts = parts[:-1]
    return parts


def _table_row_parts(row: str) -> list[str | _TranslationUnit]:
    cells, separators = _split_unescaped_pipes(row)
    leading_pipe = row.lstrip().startswith("|")
    trailing_pipe = row.rstrip().endswith("|")
    result: list[str | _TranslationUnit] = []

    for cell_index, cell in enumerate(cells):
        is_structural_edge = (cell_index == 0 and leading_pipe) or (
            cell_index == len(cells) - 1 and trailing_pipe
        )
        if is_structural_edge:
            result.append(cell)
        else:
            leading, content, trailing = _outer_whitespace(cell)
            result.extend((leading, _TranslationUnit(content, table_cell=True), trailing))
        if cell_index < len(separators):
            result.append(separators[cell_index])
    return result


def _split_unescaped_pipes(value: str) -> tuple[list[str], list[str]]:
    parts: list[str] = []
    separators: list[str] = []
    start = 0
    in_code = False
    code_ticks = 0
    index = 0
    while index < len(value):
        char = value[index]
        if char == "`":
            run_end = index
            while run_end < len(value) and value[run_end] == "`":
                run_end += 1
            run_length = run_end - index
            if not in_code:
                in_code = True
                code_ticks = run_length
            elif run_length == code_ticks:
                in_code = False
                code_ticks = 0
            index = run_end
            continue
        if char == "|" and not in_code and (index == 0 or value[index - 1] != "\\"):
            parts.append(value[start:index])
            separators.append("|")
            start = index + 1
        index += 1
    parts.append(value[start:])
    return parts, separators


def _has_unescaped_pipe(value: str) -> bool:
    _, separators = _split_unescaped_pipes(value)
    return bool(separators)


def _text_with_outer_whitespace(value: str) -> list[str | _TranslationUnit]:
    leading, content, trailing = _outer_whitespace(value)
    return [leading, _TranslationUnit(content), trailing]


def _outer_whitespace(value: str) -> tuple[str, str, str]:
    match = re.match(r"^(\s*)(.*?)(\s*)$", value, re.DOTALL)
    if not match:
        return "", value, ""
    return match.group(1), match.group(2), match.group(3)


def _translate_inline_safely(
    text: str,
    translate: Callable[[str], str],
    max_fragment_chars: int,
) -> str:
    protected: list[str] = []

    def replace(match: re.Match[str]) -> str:
        protected.append(match.group(0))
        return f"⟪DQAS_MD_{len(protected) - 1:04d}⟫"

    masked = _PROTECTED_INLINE_PATTERN.sub(replace, text)
    if not protected:
        return _translate_in_chunks(text, translate, max_fragment_chars)

    translated = _translate_in_chunks(masked, translate, max_fragment_chars)
    expected = [f"⟪DQAS_MD_{index:04d}⟫" for index in range(len(protected))]
    found = [
        f"⟪DQAS_MD_{int(index):04d}⟫"
        for index in _PLACEHOLDER_PATTERN.findall(translated)
    ]
    if found != expected:
        return _translate_around_protected(text, translate, max_fragment_chars)

    for index, literal in enumerate(protected):
        translated = translated.replace(f"⟪DQAS_MD_{index:04d}⟫", literal)
    return translated


def _translate_around_protected(
    text: str,
    translate: Callable[[str], str],
    max_fragment_chars: int,
) -> str:
    output: list[str] = []
    position = 0
    for match in _PROTECTED_INLINE_PATTERN.finditer(text):
        human_text = text[position:match.start()]
        output.append(_translate_preserving_outer_whitespace(human_text, translate, max_fragment_chars))
        output.append(match.group(0))
        position = match.end()
    tail = text[position:]
    output.append(_translate_preserving_outer_whitespace(tail, translate, max_fragment_chars))
    return "".join(output)


def _translate_preserving_outer_whitespace(
    value: str,
    translate: Callable[[str], str],
    max_fragment_chars: int,
) -> str:
    if not _contains_language_text(value):
        return value
    leading, content, trailing = _outer_whitespace(value)
    return f"{leading}{_translate_in_chunks(content, translate, max_fragment_chars)}{trailing}"


def _translate_in_chunks(
    value: str,
    translate: Callable[[str], str],
    max_fragment_chars: int,
) -> str:
    limit = max(100, int(max_fragment_chars or 4000))
    if len(value) <= limit:
        return _translate_or_source(value, translate)

    chunks: list[str] = []
    remaining = value
    while len(remaining) > limit:
        split_at = max(
            remaining.rfind(". ", 0, limit),
            remaining.rfind("! ", 0, limit),
            remaining.rfind("? ", 0, limit),
            remaining.rfind("; ", 0, limit),
            remaining.rfind(" ", 0, limit),
        )
        if split_at < limit // 2:
            split_at = limit
        else:
            split_at += 1
        chunks.append(remaining[:split_at].strip())
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return " ".join(_translate_or_source(chunk, translate) for chunk in chunks if chunk)


def _translate_or_source(value: str, translate: Callable[[str], str]) -> str:
    translated = str(translate(value) or "").strip()
    return translated or value


def _single_line(value: str, escape_pipes: bool) -> str:
    result = re.sub(r"\s*\r?\n\s*", " ", value).strip()
    if escape_pipes:
        result = re.sub(r"(?<!\\)\|", r"\|", result)
    return result


def _contains_language_text(value: str) -> bool:
    return any(char.isalpha() for char in value)


def _split_line_ending(value: str) -> tuple[str, str]:
    if value.endswith("\r\n"):
        return value[:-2], "\r\n"
    if value.endswith("\n") or value.endswith("\r"):
        return value[:-1], value[-1]
    return value, ""
