"""Turn PDF, DOCX and MP4 files into text segments with their location."""

import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)

SUPPORTED = {".pdf", ".docx", ".mp4"}
SILENCE_RMS = 0.001


class ExtractionError(Exception):
    """The file cannot be turned into text. The message is shown to users."""


class ModelLoadError(Exception):
    """The speech model is unavailable. This is not the student's fault."""


@dataclass
class Segment:
    text: str
    page: int = None
    paragraph: int = None
    start: float = None  # seconds, video only
    end: float = None


@dataclass
class Document:
    name: str
    kind: str
    segments: list = field(default_factory=list)
    warning: str = None


def _edge_key(line):
    """Compare header/footer lines while ignoring page numbers.

    Only "page N" at the start or end of a line is ignored. Other numbers
    stay, so body lines such as "Revenue in 2023" and "Revenue in 2024" are
    not mistaken for a header.
    """
    number = r"page\s*\d+(\s*(of|/)\s*\d+)?"
    return re.sub(rf"^{number}|\b{number}$", "page #", line.strip().lower())


def strip_headers_footers(pages):
    """Drop page numbers and lines repeated at the top or bottom of pages.

    `pages` is a list of lists of lines.
    """
    edges = Counter()
    for lines in pages:
        for key in {_edge_key(x) for x in lines[:2] + lines[-2:]}:
            edges[key] += 1
    needed = max(2, int(len(pages) * 0.6 + 0.5))
    repeated = {k for k, n in edges.items() if n >= needed}

    cleaned = []
    for lines in pages:
        kept = []
        for i, line in enumerate(lines):
            at_edge = i < 2 or i >= len(lines) - 2
            if at_edge and _edge_key(line) in repeated:
                continue
            if at_edge and re.fullmatch(
                    r"(page\s*)?\d+(\s*(of|/)\s*\d+)?", line.strip(), re.I):
                continue
            kept.append(line)
        cleaned.append(kept)
    return cleaned


def extract_pdf(path):
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    if reader.is_encrypted and not reader.decrypt(""):
        raise ExtractionError("PDF is password protected")
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append([x for x in text.splitlines() if x.strip()])
    return [
        Segment("\n".join(lines), page=number)
        for number, lines in enumerate(strip_headers_footers(pages), 1)
        if lines
    ]


def extract_docx(path):
    """Read body paragraphs and tables. Word headers/footers are not read."""
    from docx import Document as Docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    doc = Docx(str(path))
    texts = []
    for child in doc.element.body.iterchildren():
        if child.tag.endswith("}p"):
            texts.append(Paragraph(child, doc).text)
        elif child.tag.endswith("}tbl"):
            for row in Table(child, doc).rows:
                cells = [c.text.strip() for c in row.cells]
                # merged cells repeat the same text
                texts.append(" ".join(dict.fromkeys(c for c in cells if c)))
    return [
        Segment(text, paragraph=number)
        for number, text in enumerate((t for t in texts if t.strip()), 1)
    ]


def read_audio(path, rate=16000):
    """Decode the audio track to the mono float samples Whisper expects.

    faster-whisper has its own decoder, but it fails with newer PyAV versions.
    """
    import av
    import numpy as np

    with av.open(str(path)) as container:
        if not container.streams.audio:
            raise ExtractionError("video has no audio track")
        resampler = av.AudioResampler(format="s16", layout="mono", rate=rate)
        blocks = [
            out.to_ndarray()[0]
            for frame in container.decode(audio=0)
            for out in resampler.resample(frame)
        ]
        blocks += [out.to_ndarray()[0] for out in resampler.resample(None)]
    if not blocks:
        raise ExtractionError("audio track is empty")
    return np.concatenate(blocks).astype(np.float32) / 32768.0


class Transcriber:
    """Lazy wrapper so Whisper loads only when a video is present."""

    def __init__(self, model_name):
        self.model_name = model_name
        self._model = None

    def __call__(self, path):
        import numpy as np
        from faster_whisper import WhisperModel

        audio = read_audio(path)
        if np.sqrt(np.mean(audio ** 2)) < SILENCE_RMS:
            raise ExtractionError("audio track is silent")

        if self._model is None:
            try:
                self._model = WhisperModel(
                    self.model_name, device="cpu", compute_type="int8")
            except Exception as error:
                raise ModelLoadError(
                    f"could not load speech model '{self.model_name}'. "
                    "Check the internet connection and run "
                    f"scripts/download_models.py ({error})") from error
        # The voice filter stops Whisper inventing text over non-speech.
        segments, _ = self._model.transcribe(
            audio, vad_filter=True, word_timestamps=True,
            condition_on_previous_text=False)

        # Regroup words into sentences so each has its own time range.
        result, words = [], []
        for segment in segments:
            for word in segment.words:
                words.append(word)
                if word.word.rstrip().endswith((".", "?", "!")):
                    result.append(_join_words(words))
                    words = []
        if words:
            result.append(_join_words(words))
        return result


def _join_words(words):
    text = "".join(w.word for w in words).strip()
    return Segment(text, start=words[0].start, end=words[-1].end)


def extract(path, transcriber):
    """Extract one file. File problems are stored in `warning`, not raised."""
    path = Path(path)
    suffix = path.suffix.lower()
    document = Document(path.name, suffix.lstrip("."))
    try:
        if suffix not in SUPPORTED:
            raise ExtractionError(f"unsupported file type '{suffix}'")
        if path.stat().st_size == 0:
            raise ExtractionError("file is empty (0 bytes)")
        readers = {".pdf": extract_pdf, ".docx": extract_docx,
                   ".mp4": transcriber}
        document.segments = readers[suffix](path)
        if not any(s.text.strip() for s in document.segments):
            raise ExtractionError(
                "no extractable text (scanned images or no speech)")
    except ModelLoadError:
        raise  # stop the run instead of blaming the file
    except ExtractionError as error:
        document.warning = str(error)
    except Exception as error:  # a bad file must not stop the batch
        document.warning = (
            f"unreadable or corrupted file ({type(error).__name__}: {error})")
    if document.warning:
        document.segments = []
        log.warning("Skipping %s: %s", document.name, document.warning)
    return document
