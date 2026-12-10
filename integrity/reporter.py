"""Build the JSON and Markdown reports."""

import csv
import json
from pathlib import Path

from . import similarity

CONTEXT_LIMIT = 600


def _location(prefix, sentence_list):
    first, last = sentence_list[0], sentence_list[-1]
    found = {}
    if first.page is not None:
        found[f"{prefix}_page"] = first.page
    if first.paragraph is not None:
        found[f"{prefix}_paragraph"] = first.paragraph
    if first.start is not None:
        found[f"{prefix}_timestamp"] = (
            f"{first.timestamp().split(' - ')[0]} - "
            f"{last.timestamp().split(' - ')[1]}")
    return found


def _context(sentences, chunks, doc_start, row):
    """The chunk around a sentence, so reviewers see it in context."""
    local = row - doc_start
    for first, last in chunks:
        if first <= local <= last:
            text = " ".join(
                s.text for s in sentences[doc_start + first:
                                          doc_start + last + 1])
            if len(text) <= CONTEXT_LIMIT:
                return text
            at = max(0, text.find(sentences[row].text) - CONTEXT_LIMIT // 4)
            return "..." + text[at:at + CONTEXT_LIMIT] + "..."
    return sentences[row].text


def _entry(group, sentences, sources, chunks, doc_start):
    query = [sentences[m.query] for m in group]
    matched = [sources[i] for i in
               dict.fromkeys(m.source for m in group)]
    weights = [s.words for s in query]
    score = sum(m.score * w for m, w in zip(group, weights)) / sum(weights)
    query_text = " ".join(s.text for s in query)
    source_text = " ".join(s.text for s in matched)
    lexical = similarity.lexical_scores(query_text, source_text)
    kinds = {m.kind for m in group}
    return {
        "matched_file": matched[0].doc,
        "similarity_score": round(min(score, 1.0), 2),
        "match_type": kinds.pop() if len(kinds) == 1 else "mixed",
        "word_jaccard": round(lexical["jaccard"], 2),
        "edit_similarity": round(lexical["edit_ratio"], 2),
        "query_passage": query_text,
        "matched_passage": source_text,
        "query_context": _context(sentences, chunks, doc_start, group[0].query),
        "location": {**_location("query", query),
                     **_location("matched", matched)},
    }


def risk_level(peer, external, ai, config):
    """AI likelihood alone never gives HIGH: the estimate is too weak."""
    overlap = max(peer, external)
    if overlap >= config.high_similarity:
        return "HIGH"
    if overlap >= config.medium_similarity:
        return "MEDIUM"
    if ai is not None and ai >= config.high_ai:
        return "MEDIUM"
    return "LOW"


def _explain(report, is_video):
    scores = report["scores"]
    parts = []
    for key, label in (("peer_matches", "other submissions"),
                       ("multimodal_matches", "other submissions across "
                                              "video and text"),
                       ("external_matches", "reference sources")):
        found = report[key]
        if found:
            names = ", ".join(dict.fromkeys(m["matched_file"] for m in found))
            parts.append(f"{len(found)} passage(s) overlap {label}: {names}.")
    if not parts:
        parts.append("No overlapping passages were found.")
    if report["boilerplate_sentences"]:
        parts.append(
            f"{len(report['boilerplate_sentences'])} shared template "
            "sentence(s) were excluded from the scores.")
    if scores["ai_generated_probability"] is not None:
        parts.append(
            "The AI figure is a statistical indicator only and must not be "
            "used as proof.")
    if is_video:
        parts.append("Video text is machine transcribed; check the audio.")
    parts.append(
        "Overlap does not show who copied from whom; a reviewer must decide.")
    return " ".join(parts)


def build_report(document, sentences, references, chunks, doc_start,
                 peer_matches, external_matches, ai, config):
    report = {
        "document_id": document.name,
        "status": "skipped" if document.warning else "analyzed",
        "total_integrity_risk": "UNSCORED",
        "scores": {
            "peer_similarity_percentage": None,
            "external_similarity_percentage": None,
            "ai_generated_probability": None,
        },
        "peer_matches": [],
        "multimodal_matches": [],
        "external_matches": [],
        "boilerplate_sentences": [],
        "ai_details": None if document.warning else ai,
        "explanations": "",
    }
    if document.warning:
        report["explanations"] = (
            f"File was not analyzed: {document.warning}. "
            "Please ask for a new copy or review it manually.")
        return report

    own = [s for s in sentences if s.doc == document.name]
    report["boilerplate_sentences"] = [
        s.text for s in own if s.boilerplate]
    for found, sources, external in (
            (peer_matches, sentences, False),
            (external_matches, references, True)):
        mine = [m for m in found
                if sentences[m.query].doc == document.name]
        score_key = ("external" if external else "peer")
        report["scores"][f"{score_key}_similarity_percentage"] = (
            similarity.coverage(mine, sentences, document.name, config))
        for group in similarity.group_passages(mine, sentences, sources):
            entry = _entry(group, sentences, sources, chunks, doc_start)
            if external:
                key = "external_matches"
            elif (document.kind == "mp4") != entry[
                    "matched_file"].lower().endswith(".mp4"):
                key = "multimodal_matches"
            else:
                key = "peer_matches"
            report[key].append(entry)
    for key in ("peer_matches", "multimodal_matches", "external_matches"):
        report[key].sort(key=lambda m: -m["similarity_score"])

    scores = report["scores"]
    scores["ai_generated_probability"] = ai["probability"]
    report["total_integrity_risk"] = risk_level(
        scores["peer_similarity_percentage"],
        scores["external_similarity_percentage"], ai["probability"], config)
    if not any(similarity.is_scorable(s, config) for s in own):
        report["total_integrity_risk"] = "UNSCORED"
        report["explanations"] = (
            "Too little original text to score (only short or template "
            "sentences). Review manually.")
        return report
    report["explanations"] = _explain(report, document.kind == "mp4")
    return report


def _percent(value):
    return "n/a" if value is None else f"{value}%"


def to_markdown(report):
    scores = report["scores"]
    lines = [
        f"# Integrity report: {report['document_id']}",
        "",
        f"**Risk: {report['total_integrity_risk']}**",
        "",
        "| Peer similarity | External match | AI likelihood (indicative) |",
        "|---|---|---|",
        f"| {_percent(scores['peer_similarity_percentage'])} "
        f"| {_percent(scores['external_similarity_percentage'])} "
        f"| {_percent(scores['ai_generated_probability'])} |",
        "",
        report["explanations"],
    ]
    for key, title in (("peer_matches", "Peer matches"),
                       ("multimodal_matches", "Cross-modal matches"),
                       ("external_matches", "External matches")):
        if not report[key]:
            continue
        lines += ["", f"## {title}"]
        for number, match in enumerate(report[key], 1):
            where = ", ".join(
                f"{k.replace('_', ' ')} {v}"
                for k, v in match["location"].items())
            lines += [
                "",
                f"### {number}. {match['matched_file']} "
                f"({match['match_type']}, cosine "
                f"{match['similarity_score']:.2f}, word overlap "
                f"{match['word_jaccard']:.2f})",
                *([f"Location: {where}"] if where else []),
                "",
                "**This submission:**",
                f"> {match['query_passage']}",
                "",
                "**Source:**",
                f"> {match['matched_passage']}",
            ]
    if report["boilerplate_sentences"]:
        lines += ["", "## Excluded template text", ""]
        lines += [f"- {text}" for text in report["boilerplate_sentences"]]
    return "\n".join(lines) + "\n"


def _report_stem(name):
    # keep the extension so a.pdf and a.docx do not overwrite each other
    return name.replace("/", "__")


def write_reports(reports, output_dir):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for report in reports:
        stem = _report_stem(report["document_id"])
        (output / f"{stem}.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False),
            encoding="utf-8")
        (output / f"{stem}.md").write_text(
            to_markdown(report), encoding="utf-8")
    _write_summary(reports, output)


def _write_summary(reports, output):
    names = [r["document_id"] for r in reports]
    matrix = {}
    for report in reports:
        row = {}
        for match in report["peer_matches"] + report["multimodal_matches"]:
            other = match["matched_file"]
            row[other] = max(row.get(other, 0), match["similarity_score"])
        matrix[report["document_id"]] = row

    with open(output / "similarity_matrix.csv", "w", newline="",
              encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["document"] + names)
        for name in names:
            writer.writerow(
                [name] + [matrix[name].get(other, "") for other in names])

    lines = ["# Batch summary", "",
             "| Document | Risk | Peer | External | AI | Matched with |",
             "|---|---|---|---|---|---|"]
    for report in reports:
        scores = report["scores"]
        name = report["document_id"]
        lines.append(
            f"| [{name}]({_report_stem(name).replace(' ', '%20')}.md) "
            f"| {report['total_integrity_risk']} "
            f"| {_percent(scores['peer_similarity_percentage'])} "
            f"| {_percent(scores['external_similarity_percentage'])} "
            f"| {_percent(scores['ai_generated_probability'])} "
            f"| {', '.join(matrix[name]) or '-'} |")
    (output / "summary.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")
    (output / "summary.json").write_text(json.dumps(
        [{k: r[k] for k in ("document_id", "status",
                            "total_integrity_risk", "scores")}
         for r in reports], indent=2), encoding="utf-8")
