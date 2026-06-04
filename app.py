from flask import Flask, render_template, request, jsonify, send_file, Response
from flask_cors import CORS
from openai import OpenAI
import requests as http_requests
import os
import io
import base64
import json
import PyPDF2
import docx
import fitz  # PyMuPDF
from fpdf import FPDF

app = Flask(__name__)
CORS(app)

# ── Model 1: Text Summarization ──
text_client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key="YOUR_API_KEY"
)
TEXT_MODEL = "abacusai/dracarys-llama-3.1-70b-instruct"

# ── Model 2: Vision ──
KIMI_API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
KIMI_API_KEY = "YOUR_API_KEY"
VISION_MODEL = "moonshotai/kimi-k2.5"

# ── Model 3: Structured Output ──
nemotron_client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key="YOUR_API_KEY"
)
NEMOTRON_MODEL = "nvidia/llama-3.3-nemotron-super-49b-v1.5"

# ── NEW: Config for large text handling ──
MAX_TEXT_LENGTH = 5000
CHUNK_SIZE = 1500

# ── Prompts ──
MODE_PROMPTS = {
    "notes": """You are an expert study-notes generator.""",
    "flowchart": """You are a Mermaid.js diagram expert.""",
    "exam": """You are an expert exam preparation assistant."""
}

DIFFICULTY_PREFIX = {
    "simple": "Use simple, easy-to-understand language.",
    "intermediate": "Use clear academic language.",
    "advanced": "Use technical, in-depth explanation."
}

TEXT_EXTS = {'txt'}
DOC_EXTS = {'pdf', 'docx'}
IMAGE_EXTS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
VIDEO_EXTS = {'mp4', 'webm'}
ALL_MEDIA_EXTS = IMAGE_EXTS | VIDEO_EXTS

MIME_MAP = {
    'png': 'image/png', 'jpg': 'image/jpeg', 'jpeg': 'image/jpeg',
    'gif': 'image/gif', 'webp': 'image/webp',
    'mp4': 'video/mp4', 'webm': 'video/webm',
}


# ── NEW: Chunking Logic ──
def split_text_into_chunks(text, chunk_size=CHUNK_SIZE):
    """Split large text into smaller chunks"""
    words = text.split()
    chunks = []
    current = []

    for word in words:
        current.append(word)
        if len(current) >= chunk_size:
            chunks.append(' '.join(current))
            current = []

    if current:
        chunks.append(' '.join(current))

    return chunks


# ── NEW: Multi-stage summarization ──
def summarize_large_text(text, mode, difficulty):
    chunks = split_text_into_chunks(text)

    summaries = []

    for chunk in chunks:
        if mode in ('notes', 'flowchart', 'exam'):
            summary = ''.join(stream_nemotron(chunk, mode, difficulty))
        else:
            summary = ''.join(stream_dracarys(chunk, difficulty))

        summaries.append(summary)

    combined_text = "\n\n".join(summaries)

    if mode in ('notes', 'flowchart', 'exam'):
        return stream_nemotron(combined_text, mode, difficulty)
    else:
        return stream_dracarys(combined_text, difficulty)


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/summarize', methods=['POST'])
def summarize():
    text_content = ''
    media_parts = []

    uploaded_files = request.files.getlist('files') + request.files.getlist('file')

    for file in uploaded_files:
        if file.filename == '':
            continue

        ext = file.filename.rsplit('.', 1)[-1].lower()

        try:
            if ext in TEXT_EXTS:
                text_content += file.read().decode('utf-8') + '\n'

            elif ext == 'pdf':
                reader = PyPDF2.PdfReader(file)
                extracted = ''.join(page.extract_text() or '' for page in reader.pages)

                if not extracted.strip():
                    file.seek(0)
                    doc = fitz.open(stream=file.read(), filetype="pdf")

                    for i in range(min(len(doc), 20)):
                        pix = doc[i].get_pixmap(dpi=150)
                        b64 = base64.b64encode(pix.tobytes("png")).decode()
                        media_parts.append({
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{b64}"}
                        })
                else:
                    text_content += extracted + '\n'

            elif ext == 'docx':
                doc = docx.Document(file)
                text_content += '\n'.join(p.text for p in doc.paragraphs) + '\n'

            elif ext in ALL_MEDIA_EXTS:
                raw = file.read()
                b64 = base64.b64encode(raw).decode()
                mime = MIME_MAP.get(ext, 'application/octet-stream')

                media_parts.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime};base64,{b64}"}
                })

            else:
                return jsonify({'error': f'Unsupported file type: {ext}'}), 400

        except Exception as e:
            return jsonify({'error': str(e)}), 500

    if not text_content and 'text' in request.form:
        text_content = request.form['text']

    if not text_content.strip() and not media_parts:
        return jsonify({'error': 'No input provided'}), 400

    mode = request.form.get('mode', 'summarize').lower()
    difficulty = request.form.get('difficulty', 'intermediate').lower()
    has_media = len(media_parts) > 0

    text_content = text_content.strip()

    if has_media:
        return Response(stream_kimi(text_content, media_parts), mimetype='text/plain')

    # 🚀 NEW: Large file detection and chunking trigger
    if len(text_content) > MAX_TEXT_LENGTH:
        return Response(
            summarize_large_text(text_content, mode, difficulty),
            mimetype='text/plain'
        )

    elif mode in ('notes', 'flowchart', 'exam'):
        return Response(stream_nemotron(text_content, mode, difficulty), mimetype='text/plain')

    else:
        return Response(stream_dracarys(text_content, difficulty), mimetype='text/plain')


def stream_dracarys(text, difficulty):
    prompt = f"{DIFFICULTY_PREFIX[difficulty]}\n\nSummarize:\n{text}"

    completion = text_client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        stream=True
    )

    for chunk in completion:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def stream_nemotron(text, mode, difficulty):
    system_prompt = f"{DIFFICULTY_PREFIX[difficulty]}\n\n{MODE_PROMPTS[mode]}"

    completion = nemotron_client.chat.completions.create(
        model=NEMOTRON_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        stream=True
    )

    for chunk in completion:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


def stream_kimi(text, media_parts):
    yield "Media processing..."


@app.route('/export_docx', methods=['POST'])
def export_docx():
    data = request.json
    doc = docx.Document()
    doc.add_paragraph(data.get('text', ''))

    stream = io.BytesIO()
    doc.save(stream)
    stream.seek(0)

    return send_file(stream, as_attachment=True, download_name='summary.docx')


@app.route('/export_pdf', methods=['POST'])
def export_pdf():
    data = request.json
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    pdf.multi_cell(0, 10, data.get('text', ''))

    stream = io.BytesIO(pdf.output())
    stream.seek(0)

    return send_file(stream, as_attachment=True, download_name='summary.pdf')


if __name__ == '__main__':
    app.run(debug=True)