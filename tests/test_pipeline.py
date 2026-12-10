"""Fast tests that need no model downloads."""

from integrity import chunking, extractors, similarity
from integrity.chunking import Sentence
from integrity.config import Config
from integrity.index import VectorIndex
from integrity.reporter import risk_level


def no_transcriber(path):
    raise AssertionError("not expected to run")


def test_empty_file_is_flagged(tmp_path):
    path = tmp_path / "empty.pdf"
    path.write_bytes(b"")
    assert "empty" in extractors.extract(path, no_transcriber).warning


def test_corrupted_files_do_not_raise(tmp_path):
    for name in ("bad.pdf", "bad.docx"):
        path = tmp_path / name
        path.write_bytes(b"this is not a real document")
        document = extractors.extract(path, no_transcriber)
        assert document.warning and not document.segments


def test_corrupted_video_does_not_raise(tmp_path):
    path = tmp_path / "bad.mp4"
    path.write_bytes(b"not a video")
    document = extractors.extract(path, extractors.Transcriber("tiny.en"))
    assert "corrupted" in document.warning


def test_silent_video_is_reported_as_silent(tmp_path):
    """Decodes real audio, so a broken decoder cannot pass unnoticed."""
    import av
    import numpy as np

    path = tmp_path / "silent.mp4"
    with av.open(str(path), "w") as container:
        audio = container.add_stream("aac", rate=16000)
        audio.layout = "mono"
        frame = av.AudioFrame.from_ndarray(
            np.zeros((1, 16000), dtype=np.float32), format="fltp",
            layout="mono")
        frame.sample_rate = 16000
        container.mux(audio.encode(frame))
        container.mux(audio.encode())
    document = extractors.extract(path, extractors.Transcriber("tiny.en"))
    assert document.warning == "audio track is silent"


def test_unsupported_type_is_flagged(tmp_path):
    path = tmp_path / "notes.pptx"
    path.write_bytes(b"x")
    assert "unsupported" in extractors.extract(path, no_transcriber).warning


def test_headers_and_page_numbers_are_removed():
    pages = [["Spring Contest", f"Body of page {n} is unique.", f"Page {n}"]
             for n in "123"]
    cleaned = extractors.strip_headers_footers(pages)
    assert cleaned == [[f"Body of page {n} is unique."] for n in "123"]


def test_lines_differing_only_by_numbers_are_kept():
    pages = [["Revenue in 2023 was 40 lakh.", "The team grew quickly."],
             ["Revenue in 2024 was 90 lakh.", "Costs also went up."]]
    assert extractors.strip_headers_footers(pages) == pages


def test_normalize_rejoins_hyphenated_words():
    assert chunking.normalize("inte-\ngrity   check") == "integrity check"


def test_decimals_do_not_split_sentences():
    assert len(chunking.split_sentences(
        "Margins fell 4.2 percent. Costs rose.")) == 2


def test_abbreviations_and_quotes():
    assert chunking.split_sentences(
        'Dr. Rao paid Rs. 500 today. She said "no." He left.') == [
            "Dr. Rao paid Rs. 500 today.", 'She said "no."', "He left."]


def test_headings_and_bullets_are_separated():
    text = "Executive Summary\nPower fails daily.\n• Fix pumps\n• Train staff"
    assert chunking.split_blocks(text) == [
        "Executive Summary", "Power fails daily.", "Fix pumps", "Train staff"]


def test_chunks_overlap_and_cover_everything():
    sentences = [Sentence("d", i, "one two three four") for i in range(10)]
    chunks = chunking.make_chunks(
        sentences, lambda text: len(text.split()), 12, 4)
    assert chunks[0] == (0, 2)
    assert chunks[1][0] == 2
    assert chunks[-1][1] == 9


def test_verbatim_match_survives_one_wrong_word():
    source = ("A battery bank will store enough energy to run street lights "
              "and the health post through the night")
    heard = source.replace("post", "boast")
    kind, _ = similarity.classify(heard, source, 0.7, Config())
    assert kind == "verbatim"


def test_unrelated_text_is_not_a_match():
    assert similarity.classify(
        "The bus is late every single morning.",
        "Our museum holds a fine set of looms.", 0.2, Config()) is None


def test_coverage_ignores_boilerplate_and_headings():
    config = Config()
    sentences = [
        Sentence("q", 0, "Introduction"),
        Sentence("q", 1, "this template line is shared by every team here",
                 boilerplate=True),
        Sentence("q", 2, "an original sentence with exactly eight words here"),
        Sentence("q", 3, "a copied sentence with exactly eight words here"),
    ]
    match = similarity.Match(3, 0, 0.9, "verbatim", {})
    assert similarity.coverage([match], sentences, "q", config) == 50.0


def _identical(owners):
    """Sentences with identical text and vectors, one per owner."""
    import numpy as np

    sentences = [
        Sentence(doc, i, "this very same sentence appears in each file")
        for i, doc in enumerate(owners)]
    vectors = np.ones((len(owners), 4), dtype="float32") / 2
    return sentences, vectors, VectorIndex(vectors, owners)


def test_a_document_never_matches_itself():
    sentences, vectors, index = _identical(["a", "a", "b"])
    matches = similarity.find_matches(
        sentences, vectors, index, sentences, Config(), exclude_self=True)
    assert all(sentences[m.source].doc != sentences[m.query].doc
               for m in matches)
    assert len(matches) == 3


def test_text_in_four_documents_is_boilerplate():
    for owners, expected in ((["a", "b", "c"], False),
                             (["a", "b", "c", "d"], True)):
        sentences, vectors, index = _identical(owners)
        similarity.mark_boilerplate(sentences, vectors, index, Config())
        assert all(s.boilerplate is expected for s in sentences)


def test_ai_score_alone_never_gives_high_risk():
    assert risk_level(0, 0, 100, Config()) == "MEDIUM"
    assert risk_level(50, 0, None, Config()) == "HIGH"
