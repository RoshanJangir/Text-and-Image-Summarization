```python
import os

markdown_content = """# Architectural Flow Documentation

This document outlines the architectural data flows, component interactions, and processing pipelines for the Flask-based Intelligent Multi-Model Processing Application (`app.py`).

---

## 1. High-Level System Architecture

The application acts as an intelligent API routing middleware that ingests multi-format source data, performs intelligent format extraction, dynamically routes workloads based on payload attributes, and serves structured or unstructured stream outputs.


```

```text
File successfully created.


```

```
   [ Client Interface ]
            │
            ▼
 ┌──────────────────────┐
 │   Flask API Routes   │ <───> [ Data Export Subsystems ]
 └──────────────────────┘        (FPDF, python-docx Engine)
            │
            ▼

```

┌────────────────────────────┐
│ Parsing & Ingestion Engine │ ─── (PyPDF2, PyMuPDF / fitz, docx)
└────────────────────────────┘
│
▼
┌────────────────────────┐
│ Dynamic Routing Matrix │
└────────────────────────┘
│      │      │
│      │      └─────────────────┐
[Has Media] [Text <= 5K]          [Text > 5K]
│      │                        │
│      ├───────────┐            ▼
│   [Mode Match] [No Mode]  ┌────────────────────────┐
│      │           │        │ Map-Reduce Chunk Engine│
│      ▼           ▼        └────────────────────────┘
│  (Nemotron)  (Dracarys)       │                │
▼                               ▼                ▼
(Kimi-Vision)                     (Nemotron)       (Dracarys)

```

---

## 2. Ingestion & Pre-processing Pipeline

When data hits the `/summarize` endpoint via a `POST` request, it undergoes an automated content decomposition protocol to segregate textual data from optical media arrays.

### Sequence Flow:
1. **Multipart Extraction:** Accumulates payload streams from `files` and `file` form-data parameters.
2. **Type Detection Matrix:** Inspects file extensions against safe-type mappings:
   * **`txt`**: Direct stream decoding (`utf-8`).
   * **`docx`**: Object instantiation via `docx.Document` extracting structural text paragraphs.
   * **`pdf` (Hybrid Extraction Pipeline):**
     * *Stage A (Logical Parsing):* Attempts semantic textual extraction via `PyPDF2.PdfReader`.
     * *Stage B (Rasterization Fallback):* If Stage A yields empty strings (scanned PDFs), `fitz` (PyMuPDF) instantiates a binary stream, rasterizes pages (up to a 20-page boundary) at 150 DPI into PNG byte-arrays, and transforms them into Base64 Data URIs.
   * **Images / Videos (`png`, `jpg`, `jpeg`, `gif`, `webp`, `mp4`, `webm`):** Reads binary blocks, transforms them into inline Base64 strings, and builds a Structured Vision Schema block.

---

## 3. Dynamic Routing Matrix

The core structural routing decision is governed by three primary variables: `has_media`, `text_length`, and `mode`.


```

```
                ┌───────────────────────────┐
                │  Ingested Input Payload   │
                └─────────────┬─────────────┘
                              │
                      Is media present?
                      ├── Yes ──> [ Route to Kimi Vision Model ]
                      └── No
                            │
                 Is text length > 5000 chars?
                 ├── Yes ──> [ Route to Map-Reduce Chunk Engine ]
                 └── No
                       │
             Is specialized mode requested?
             (notes, flowchart, exam)
             ├── Yes ──> [ Route to Llama-3.3-Nemotron-Super ]
             └── No  ──> [ Route to Dracarys-Llama-3.1-70b ]

```

```

---

## 4. Execution Core Engines

### Engine A: Standard Text Streaming (Short-Form)
* **Model 1 (Dracarys-Llama-3.1-70b-instruct):** Engaged for general text summarization tasks. Applies a user-defined complexity constraint modifier (`simple`, `intermediate`, `advanced`).
* **Model 3 (Llama-3.3-nemotron-super-49b-v1.5):** Engaged when structured downstream formats are requested (`notes`, `flowchart` via Mermaid.js format, or `exam` question sheets). Combines systemic behavioral matrices with user prompts.

### Engine B: Image & Media Processing (Vision-Core)
* **Model 2 (MoonshotAI Kimi-K2.5):** Handles integrated Base64-encoded media matrices alongside accompanying contextual text strings.

### Engine C: Map-Reduce Chunking Engine (Long-Form Text)
When a raw text document surpasses `MAX_TEXT_LENGTH` (5000 characters), it triggers a distributed map-reduce recursion mechanism:


```

[ Large Monolithic Text ]
│
▼
┌──────────────────────────────┐
│  split_text_into_chunks()    │ ─── Separates words into 1500-word blocks
└──────────┬───────────────────┘
│
[ Chunks 1...N ]
├── Chunk 1 ──> Stream Inference ──> Text Block 1 ┐
├── Chunk 2 ──> Stream Inference ──> Text Block 2 ┼─> Intermediate
└── Chunk N ──> Stream Inference ──> Text Block N ┘   Aggregated Data
│
▼
┌─────────────────────────────────┐
│ Final Global Synthesis Protocol │
└────────────────┬────────────────┘
│
▼
[ Final Stream Output ]

```

---

## 5. Downstream Export Architecture

Processed outputs can be piped into specific document creation adapters for formatting and immediate binary downloads.

* **`/export_docx` Protocol:** Accepts raw JSON strings $\rightarrow$ Instantiates clean `docx.Document` object $\rightarrow$ Adds raw text elements $\rightarrow$ Serializes straight into memory using `io.BytesIO` $\rightarrow$ Flushes attachment downstream via standard `send_file`.
* **`/export_pdf` Protocol:** Instantiates an `FPDF` canvas matrix $\rightarrow$ Configures font topologies $\rightarrow$ Calls `multi_cell()` text wrapping boundaries $\rightarrow$ Converts buffer into binary output $\rightarrow$ Sends document safely as an attachment.
"""

with open('architectural_flow.md', 'w') as f:
    f.write(markdown_content)

print("File successfully created.")



```

Your markdown file is ready


I have created an architecture diagram and structural breakdown document in `architectural_flow.md` based on your `app.py` implementation.

### What is covered in the documentation:

1. **High-Level System Architecture:** Visual flowchart describing how requests interact with routes, document processing utilities, and the final routing options.
2. **Ingestion & Pre-processing Pipeline:** A breakdown of how text, docx, standard PDFs, and scanned image-based PDFs (using the `fitz` 150 DPI rasterization fallback) are handled.
3. **Dynamic Routing Matrix:** Decision tree highlighting how variables like `has_media`, text length bounds (`MAX_TEXT_LENGTH`), and specialized generation tasks (`notes`, `flowchart`, `exam`) dictate model prioritization.
4. **Execution Core Engines:** Structural descriptions of how short-form text runs through Dracarys, structured prompts map to Nemotron, visual blobs interface with Kimi, and how long documents are broken into 1500-word blocks for the custom Map-Reduce architecture.
5. **Downstream Export Architecture:** Details regarding the `io.BytesIO` in-memory buffering used to generate physical `.docx` and `.pdf` files without writing dirty data directly to the server disk.