"""Run the whole check over a folder."""

import gc
import logging
from pathlib import Path

from . import chunking, extractors, reporter, similarity
from .ai_detector import AIDetector
from .index import Embedder, VectorIndex

log = logging.getLogger(__name__)

# Files that sit in a submissions folder but are not submissions.
IGNORED = {"dataset_manifest.json"}


def list_files(input_dir, output_dir=None):
    """All submissions, skipping hidden files and earlier reports."""
    output = Path(output_dir).resolve() if output_dir else None
    if output == Path(input_dir).resolve():
        raise ValueError("output folder must differ from the input folder")
    return sorted(
        p for p in Path(input_dir).rglob("*")
        if p.is_file() and p.name not in IGNORED
        and not p.name.startswith((".", "~$"))
        and (output is None or output not in p.resolve().parents))


def load_text_folder(folder, embedder):
    """Read .txt/.md files (references or templates) into an index."""
    if folder is None or not Path(folder).is_dir():
        return [], None
    sentences = []
    for path in sorted(Path(folder).rglob("*")):
        if path.suffix.lower() not in {".txt", ".md"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        document = extractors.Document(
            path.name, "txt", [extractors.Segment(p) for p in
                               text.split("\n\n") if p.strip()])
        sentences.extend(chunking.to_sentences(document))
    if not sentences:
        return [], None
    vectors = embedder.encode([s.text for s in sentences])
    return sentences, VectorIndex(vectors, [s.doc for s in sentences])


def run(input_dir, output_dir, config, reference_dir=None, template_dir=None):
    """Check every file in input_dir and write reports. Returns the reports."""
    input_dir = Path(input_dir)
    files = list_files(input_dir, output_dir)
    if not files:
        raise FileNotFoundError(f"No files found in {input_dir}")

    transcriber = extractors.Transcriber(config.asr_model)
    documents = []
    for path in files:
        log.info("Reading %s", path.name)
        document = extractors.extract(path, transcriber)
        # relative path keeps names unique across subfolders
        document.name = path.relative_to(input_dir).as_posix()
        documents.append(document)

    # Free each model before loading the next, to fit in 8 GB of RAM.
    del transcriber
    gc.collect()

    log.info("Embedding and indexing")
    embedder = Embedder(config.embedding_model)
    sentences, spans, chunks = [], {}, {}
    for document in documents:
        own = chunking.to_sentences(document)
        spans[document.name] = (len(sentences), len(sentences) + len(own))
        chunks[document.name] = chunking.make_chunks(
            own, embedder.count_tokens, config.chunk_tokens,
            config.chunk_overlap_tokens)
        sentences.extend(own)

    peer_matches, external_matches = [], []
    references, reference_index = load_text_folder(reference_dir, embedder)
    if reference_index is None:
        log.warning("No reference texts found; external score will be 0")
    if sentences:
        vectors = embedder.encode([s.text for s in sentences])
        index = VectorIndex(vectors, [s.doc for s in sentences])
        _, templates = load_text_folder(template_dir, embedder)
        similarity.mark_boilerplate(
            sentences, vectors, index, config, templates)
        peer_matches = similarity.find_matches(
            sentences, vectors, index, sentences, config, exclude_self=True)
        if reference_index is not None:
            external_matches = similarity.find_matches(
                sentences, vectors, reference_index, references, config,
                exclude_self=False)

    del embedder
    gc.collect()

    log.info("Estimating AI likelihood and writing reports")
    detector = AIDetector(config)
    reports = []
    for document in documents:
        first, last = spans[document.name]
        own = sentences[first:last]
        ai = detector.estimate(
            [s.text for s in own if similarity.is_scorable(s, config)])
        reports.append(reporter.build_report(
            document, sentences, references, chunks[document.name], first,
            peer_matches, external_matches, ai, config))
    reporter.write_reports(reports, output_dir)
    return reports
