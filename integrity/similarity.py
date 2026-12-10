"""Boilerplate detection, sentence matching and coverage percentages."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

NGRAM = 5


def tokens(text):
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())


def ngrams(words, n=NGRAM):
    if len(words) < n:
        return {tuple(words)} if words else set()
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def lexical_scores(a, b):
    """Word-overlap measures, shown next to the semantic score."""
    wa, wb = tokens(a), tokens(b)
    sa, sb = set(wa), set(wb)
    grams = ngrams(wa)
    return {
        "jaccard": len(sa & sb) / len(sa | sb) if sa | sb else 0.0,
        "edit_ratio": SequenceMatcher(None, wa, wb, autojunk=False).ratio(),
        "ngram_containment":
            len(grams & ngrams(wb)) / len(grams) if grams else 0.0,
    }


@dataclass
class Match:
    query: int  # row in the sentence list
    source: int
    score: float  # cosine similarity
    kind: str  # "verbatim" or "paraphrase"
    lexical: dict


def classify(query_text, source_text, score, config):
    """Return (kind, lexical scores) or None if the pair is not a match."""
    lexical = lexical_scores(query_text, source_text)
    if lexical["ngram_containment"] >= config.verbatim_threshold:
        return "verbatim", lexical
    if score >= config.semantic_threshold:
        return "paraphrase", lexical
    return None


def mark_boilerplate(sentences, vectors, index, config, templates=None):
    """Flag text shared by many documents, or listed in a known template."""
    near = index.neighbours(vectors, config.boilerplate_threshold)
    for row, sentence in enumerate(sentences):
        docs = {index.owners[other] for other, _ in near[row]}
        docs.add(sentence.doc)
        sentence.boilerplate = len(docs) >= config.boilerplate_min_docs
    if templates is not None:
        hits = templates.neighbours(vectors, config.boilerplate_threshold)
        for sentence, found in zip(sentences, hits):
            sentence.boilerplate = sentence.boilerplate or bool(found)


def is_scorable(sentence, config):
    """Headings, short phrases and boilerplate never count either way."""
    return (not sentence.boilerplate
            and sentence.words >= config.min_sentence_words)


def find_matches(sentences, vectors, index, sources, config, exclude_self):
    """Best match per (query sentence, source document).

    `sources` is the list of sentences stored in `index`.
    """
    # Search a little below the threshold so near-verbatim text with a
    # transcription error is still examined by the n-gram test.
    near = index.neighbours(vectors, config.semantic_threshold - 0.10)
    matches = []
    for row, sentence in enumerate(sentences):
        if not is_scorable(sentence, config):
            continue
        best = {}
        for other, score in near[row]:
            source = sources[other]
            if exclude_self and source.doc == sentence.doc:
                continue
            if not is_scorable(source, config):
                continue
            found = classify(sentence.text, source.text, score, config)
            if found is None:
                continue
            if source.doc not in best or score > best[source.doc].score:
                best[source.doc] = Match(row, other, float(score), *found)
        matches.extend(best.values())
    return matches


def coverage(matches, sentences, doc, config):
    """Percentage of a document's scorable words that have any match."""
    scorable = {
        row: s.words for row, s in enumerate(sentences)
        if s.doc == doc and is_scorable(s, config)
    }
    total = sum(scorable.values())
    if not total:
        return 0.0
    matched = {m.query for m in matches if m.query in scorable}
    return round(100 * sum(scorable[r] for r in matched) / total, 1)


def group_passages(matches, sentences, sources):
    """Merge neighbouring matched sentences into longer passages."""
    ordered = sorted(
        matches, key=lambda m: (sources[m.source].doc, m.query))
    groups = []
    for match in ordered:
        if groups:
            last = groups[-1][-1]
            gap = sources[match.source].index - sources[last.source].index
            if (sources[match.source].doc == sources[last.source].doc
                    and match.query - last.query == 1
                    and sentences[match.query].doc == sentences[last.query].doc
                    and 0 <= gap <= 1):
                groups[-1].append(match)
                continue
        groups.append([match])
    return groups
