"""Normalise text, split it into sentences and group sentences into chunks."""

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class Sentence:
    doc: str
    index: int  # position inside the document
    text: str
    page: int = None
    paragraph: int = None
    start: float = None
    end: float = None
    boilerplate: bool = False

    @property
    def words(self):
        return len(self.text.split())

    def timestamp(self):
        if self.start is None:
            return None
        return f"{format_time(self.start)} - {format_time(self.end)}"


def format_time(seconds):
    seconds = int(round(seconds))
    return (f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:"
            f"{seconds % 60:02d}")


BULLET = re.compile(r"^\s*([•●▪◦*\-–]|\d{1,2}[.)])\s+")
# A full stop after these words does not end a sentence.
ABBREVIATION = re.compile(
    r"\b(dr|mr|mrs|ms|prof|st|rs|vs|fig|approx|e\.g|i\.e)\.$", re.I)


def normalize(text):
    """Unify unicode forms, rejoin hyphenated line breaks, collapse spaces."""
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return re.sub(r"\s+", " ", text).strip()


def split_blocks(text):
    """Separate headings and bullet points before line breaks are removed.

    Other line breaks are only word wrapping, so those lines are rejoined.
    """
    lines = [x for x in text.split("\n") if x.strip()]
    blocks, current = [], []
    for i, line in enumerate(lines):
        bullet = BULLET.match(line)
        if bullet and current:
            blocks.append("\n".join(current))
            current = []
        current.append(line[bullet.end():] if bullet else line)
        heading = (
            len(line.split()) <= 6
            and not line.rstrip().endswith((".", "!", "?", ",", "-"))
            and i + 1 < len(lines) and lines[i + 1].lstrip()[:1].isupper())
        if heading:
            blocks.append("\n".join(current))
            current = []
    if current:
        blocks.append("\n".join(current))
    return blocks


def split_sentences(text):
    parts = re.split(
        r"(?:(?<=[.!?])|(?<=[.!?][\"')\]]))\s+(?=[\"'(\[]?[A-Z0-9])", text)
    sentences = []
    for part in (p.strip() for p in parts):
        if sentences and ABBREVIATION.search(sentences[-1]):
            sentences[-1] += " " + part
        elif part:
            sentences.append(part)
    return sentences


def to_sentences(document):
    """Split a Document into sentences that keep their location."""
    sentences = []
    for segment in document.segments:
        for block in split_blocks(segment.text):
            for text in split_sentences(normalize(block)):
                sentences.append(Sentence(
                    document.name, len(sentences), text, segment.page,
                    segment.paragraph, segment.start, segment.end))
    return sentences


def make_chunks(sentences, count_tokens, max_tokens, overlap_tokens):
    """Pack whole sentences into chunks with a small overlap.

    Returns a list of (first, last) sentence indexes, both inclusive.
    A single sentence longer than max_tokens becomes its own chunk.
    """
    sizes = [count_tokens(s.text) for s in sentences]
    chunks, first = [], 0
    while first < len(sentences):
        last, total = first, sizes[first]
        while last + 1 < len(sentences) and total + sizes[last + 1] <= max_tokens:
            last += 1
            total += sizes[last]
        chunks.append((first, last))
        if last == len(sentences) - 1:
            break
        # step back to create the overlap, but always move forward
        next_first, shared = last + 1, 0
        while (next_first - 1 > first
               and shared + sizes[next_first - 1] <= overlap_tokens):
            next_first -= 1
            shared += sizes[next_first]
        first = next_first
    return chunks
