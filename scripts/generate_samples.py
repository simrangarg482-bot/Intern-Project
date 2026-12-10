"""Create sample_submissions/ and its ground-truth manifest.

Speech uses the built-in Windows text-to-speech voice, so run on Windows.
The generated files are committed, so running the checker does not need this.
"""

import json
import subprocess
import tempfile
from pathlib import Path

import av
import numpy as np
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer)

import sample_texts as t

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "sample_submissions"
RATE = 16000


def pdf(name, pages, header="Riverside Student Challenge"):
    style = getSampleStyleSheet()["BodyText"]

    def decorate(canvas, doc):
        canvas.setFont("Helvetica", 8)
        canvas.drawString(50, A4[1] - 30, header)
        canvas.drawCentredString(A4[0] / 2, 25, f"Page {doc.page}")

    story = []
    for number, paragraphs in enumerate(pages):
        if number:
            story.append(PageBreak())
        for text in paragraphs:
            story += [Paragraph(text, style), Spacer(1, 10)]
    SimpleDocTemplate(str(OUT / name), pagesize=A4, invariant=1).build(
        story, onFirstPage=decorate, onLaterPages=decorate)


def docx(name, paragraphs):
    document = Document()
    document.sections[0].header.paragraphs[0].text = "Student submission"
    for text in paragraphs:
        document.add_paragraph(text)
    document.save(OUT / name)


def speak(text):
    """Return 16 kHz mono samples spoken by Windows TTS."""
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "say.ps1"
        words = Path(folder) / "words.txt"
        wav = Path(folder) / "speech.wav"
        words.write_text(text, encoding="utf-8")
        script.write_text(
            "param($In, $Out)\n"
            "Add-Type -AssemblyName System.Speech\n"
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer\n"
            "$s.SetOutputToWaveFile($Out)\n"
            "$s.Speak((Get-Content -Raw -Encoding UTF8 $In))\n"
            "$s.Dispose()\n", encoding="utf-8")
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", str(script), str(words), str(wav)], check=True)
        resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
        with av.open(str(wav)) as source:
            chunks = [
                out.to_ndarray()
                for frame in source.decode(audio=0)
                for out in resampler.resample(frame)
            ]
        return np.concatenate(chunks, axis=1)[0]


def mp4(name, samples):
    """Write a plain grey video with the given mono audio."""
    seconds = len(samples) / RATE
    with av.open(str(OUT / name), "w") as container:
        video = container.add_stream("mpeg4", rate=2)
        video.width, video.height, video.pix_fmt = 320, 240, "yuv420p"
        audio = container.add_stream("aac", rate=RATE)
        audio.layout = "mono"

        grey = np.full((240, 320, 3), 128, dtype=np.uint8)
        for _ in range(int(seconds * 2) + 1):
            frame = av.VideoFrame.from_ndarray(grey, format="rgb24")
            container.mux(video.encode(frame))
        container.mux(video.encode())

        data = samples.astype(np.float32) / 32768.0
        for start in range(0, len(data), 1024):
            block = data[start:start + 1024].reshape(1, -1)
            frame = av.AudioFrame.from_ndarray(
                block, format="fltp", layout="mono")
            frame.sample_rate = RATE
            frame.pts = start
            container.mux(audio.encode(frame))
        container.mux(audio.encode())


MANIFEST = {
    "note": (
        "Pairs are unordered. Every pair not listed should NOT match. "
        "All texts were written with an AI assistant for this project, so "
        "the AI labels describe the intended style, not true authorship."),
    "peer_pairs": [
        {"a": "report_solar.pdf", "b": "copy_solar.docx",
         "relation": "exact copy"},
        {"a": "report_solar.pdf", "b": "pitch_solar.mp4",
         "relation": "cross-modal reading"},
        {"a": "strategy_a.docx", "b": "strategy_b.docx",
         "relation": "paraphrase"},
    ],
    "external_matches": [
        {"document": "essay_tides.pdf", "source": "tidal_energy.txt"},
    ],
    "ai_generated": ["ai_essay.docx"],
    "unreadable": ["empty.pdf", "silent.mp4"],
    "shared_template": ["case_library.pdf", "case_clinic.pdf",
                        "case_transit.pdf", "case_museum.docx",
                        "case_bakery.docx"],
}


def main():
    OUT.mkdir(exist_ok=True)
    reference = (ROOT / "reference_corpus" / "tidal_energy.txt").read_text(
        encoding="utf-8").split("\n\n")

    pdf("report_solar.pdf", [t.SOLAR_P1, t.SOLAR_P2 + t.SOLAR_P3])
    docx("copy_solar.docx", t.SOLAR_P1 + t.COPY_OWN)
    docx("strategy_a.docx", t.STRATEGY_A)
    docx("strategy_b.docx", t.STRATEGY_B)
    pdf("case_library.pdf", [t.CASE_PROMPT + t.CASE_LIBRARY])
    pdf("case_clinic.pdf", [t.CASE_PROMPT + t.CASE_CLINIC])
    pdf("case_transit.pdf", [t.CASE_PROMPT + t.CASE_TRANSIT])
    docx("case_museum.docx", t.CASE_PROMPT + t.CASE_MUSEUM)
    docx("case_bakery.docx", t.CASE_PROMPT + t.CASE_BAKERY)
    pdf("essay_tides.pdf",
        [t.ESSAY_TIDES_OWN + [p.strip() for p in reference[:2]]
         + t.ESSAY_TIDES_TAIL])
    docx("ai_essay.docx", t.AI_ESSAY)
    (OUT / "empty.pdf").write_bytes(b"")
    mp4("pitch_solar.mp4", speak(t.PITCH_SOLAR))
    mp4("pitch_market.mp4", speak(t.PITCH_ORIGINAL))
    mp4("silent.mp4", np.zeros(RATE * 10, dtype=np.int16))
    (OUT / "dataset_manifest.json").write_text(
        json.dumps(MANIFEST, indent=2), encoding="utf-8")
    print(f"Wrote {len(list(OUT.iterdir())) - 1} submissions to {OUT}")


if __name__ == "__main__":
    main()
