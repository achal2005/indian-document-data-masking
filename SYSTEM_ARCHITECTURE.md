# 📐 System Architecture — Indian Document Data Masking Tool v2.0

> **Purpose**: This document is a comprehensive study guide for BCA AI/ML students.
> It explains *what* the system does, *how* the AI works mathematically,
> *why* we chose this architecture, and *how data flows* from upload to download.
> Read this before diving into the code.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Data Flow — Step by Step](#2-data-flow--step-by-step)
3. [The AI Concepts Explained](#3-the-ai-concepts-explained)
   - [3.1 Legacy Pipeline: Tesseract OCR + Regex](#31-legacy-pipeline-tesseract-ocr--regex)
   - [3.2 AI Pipeline: Florence-2 Vision-Language Model](#32-ai-pipeline-florence-2-vision-language-model)
   - [3.3 Inpainting: LaMa vs Black Boxes](#33-inpainting-lama-vs-black-boxes)
4. [Architecture Design Choices](#4-architecture-design-choices)
   - [4.1 Why Modular? The Monolith Problem](#41-why-modular-the-monolith-problem)
   - [4.2 Directory Structure Rationale](#42-directory-structure-rationale)
   - [4.3 The Central Registry Pattern](#43-the-central-registry-pattern)
5. [Deployment Architecture](#5-deployment-architecture)
   - [5.1 Docker & Containerization](#51-docker--containerization)
   - [5.2 CI/CD Pipeline](#52-cicd-pipeline)
   - [5.3 Zero-Trust Local Execution](#53-zero-trust-local-execution)
6. [Glossary](#6-glossary)

---

## 1. System Overview

The **Indian Document Data Masking Tool** is a web application that automatically
detects and removes **Personally Identifiable Information (PII)** from scanned
Indian government documents (Aadhaar cards, PAN cards, Voter IDs, etc.).

### What Problem Does It Solve?

When organizations need to share or store documents, they often need to **redact**
sensitive information like Aadhaar numbers, PAN numbers, or phone numbers.
Manual redaction is:
- **Slow** — a human reviewing each document takes minutes
- **Error-prone** — humans miss things, especially in bulk
- **Inconsistent** — different people redact differently

Our tool automates this in seconds using AI.

### The Two Pipelines

The tool offers two masking pipelines that users can switch between:

```
┌─────────────────────────────────────────────────────────────┐
│                    USER UPLOADS DOCUMENT                     │
└─────────────────────┬───────────────────────────────────────┘
                      │
                      ▼
            ┌─────────────────┐
            │  Pipeline Mode? │
            └────┬───────┬────┘
                 │       │
         ┌───────┘       └───────┐
         ▼                       ▼
┌────────────────┐     ┌────────────────┐
│   🤖 AI MODE   │     │ 📐 LEGACY MODE │
│                │     │                │
│ Florence-2 VLM │     │ Tesseract OCR  │
│ (contextual    │     │ (character     │
│  detection)    │     │  recognition)  │
│       ↓        │     │       ↓        │
│ PII Filter     │     │ Regex Matching │
│ (smart filter) │     │ (pattern match)│
│       ↓        │     │       ↓        │
│ LaMa Inpaint   │     │ Black Boxes    │
│ (clean erase)  │     │ (cover + XXXX) │
└────────┬───────┘     └────────┬───────┘
         │                       │
         └───────┐       ┌───────┘
                 ▼       ▼
            ┌─────────────────┐
            │ MASKED DOCUMENT  │
            │ (Download as     │
            │  PNG, PDF, TXT)  │
            └─────────────────┘
```

---

## 2. Data Flow — Step by Step

Here is exactly what happens to a document from the moment you click "Upload"
to the moment you click "Download":

### Step 1: Upload & Load (src/processing/image_processor.py)

```
User selects file → Streamlit receives bytes → ImageProcessor.load_from_upload()
```

- **PDF files**: Converted to an image using PyMuPDF (renders the PDF page as
  pixels at 200 DPI). Falls back to pdf2image+Poppler if PyMuPDF isn't available.
- **Image files**: Loaded directly with Pillow (PIL).

### Step 2: Preprocessing (src/processing/image_processor.py)

```
Raw image → RGB conversion → EXIF orientation fix → Enhancement → Resize
```

1. **RGB Conversion**: AI models expect 3-channel (Red, Green, Blue) images.
   If the input is grayscale or RGBA, we convert it.

2. **EXIF Orientation**: When you take a photo with your phone, the image data
   might be rotated, but the phone stores a "rotation tag" in the metadata
   (called EXIF). We read this tag and physically rotate the image so the
   text appears right-side-up to the AI model.

3. **Enhancement**: We increase contrast by 50% and sharpness by 20%.
   This makes text characters more distinct from the background, improving
   detection accuracy.

4. **Resize**: If the image is larger than 2048px on its longest side,
   we scale it down. This prevents out-of-memory errors on CPU.

### Step 3a: AI Detection (src/ai/vlm_detector.py)

```
Preprocessed image → Florence-2 → text regions + PII bounding boxes
```

The Florence-2 Vision-Language Model performs two tasks:

1. **OCR_WITH_REGION**: "Read all the text in this image and tell me where
   each word is." Returns every text token with its bounding box coordinates.

2. **CAPTION_TO_PHRASE_GROUNDING**: "Find the regions that contain:
   aadhaar number, PAN number, phone number, ..." Returns bounding boxes
   around semantically matching regions.

### Step 3b: Legacy Detection (src/masking/legacy_masker.py)

```
Preprocessed image → Tesseract OCR → raw text → Regex matching
```

Tesseract is a traditional OCR engine that converts image pixels to text
characters using an LSTM neural network. Then regex patterns like
`\b[A-Z]{5}[0-9]{4}[A-Z]\b` (PAN format) scan the text for matches.

### Step 4: PII Filtering (src/processing/pii_filter.py)

```
Raw VLM results → Category matching → Overlap merging → Final PII boxes
```

Not everything Florence-2 detects is PII. The PII Filter:
1. Takes the grounding results (already categorized by the VLM)
2. Cross-checks OCR text against regex patterns (safety net)
3. Merges overlapping boxes using IoU (Intersection over Union)

### Step 5a: AI Masking — Inpainting (src/ai/inpainter.py)

```
Original image + PII mask → Inpainting engine → Clean image without PII
```

A binary mask is created: white (255) where PII was detected, black (0)
everywhere else. The inpainting engine fills the white regions with
plausible background texture.

### Step 5b: Legacy Masking — Black Boxes

```
Original image + PII positions → Draw black rectangles → Draw "XXXXX" text
```

The old approach: draw opaque black rectangles over each detected word,
then overlay white "XXXXX" text.

### Step 6: Output (src/ui/results_view.py)

```
Masked image → Display side-by-side → Offer downloads (PNG, PDF, TXT)
```

The UI shows before/after comparison, processing stats, text comparison,
and download buttons.

---

## 3. The AI Concepts Explained

### 3.1 Legacy Pipeline: Tesseract OCR + Regex

#### How Tesseract OCR Works

Tesseract (originally by HP, now Google) is an **Optical Character Recognition**
engine. Here's the simplified pipeline:

```
Image → Binarization → Line Detection → Word Segmentation → Character Recognition → Text
```

1. **Binarization**: Convert to black & white. Each pixel becomes 0 or 1.
2. **Line Detection**: Find horizontal rows of text using projection profiles.
3. **Word Segmentation**: Separate individual words by whitespace gaps.
4. **Character Recognition**: An LSTM (Long Short-Term Memory) neural network
   classifies each character. The LSTM sees a sequence of pixel columns
   and predicts the most likely character sequence.

#### The Math: LSTM Character Recognition

The LSTM processes each vertical column of pixels in a word image:

```
Input: x_t (pixel column at position t)
Hidden state: h_t = σ(W_h · [h_{t-1}, x_t] + b_h)
Output: y_t = softmax(W_y · h_t + b_y)
```

Where:
- `x_t` = a vector of pixel values in column t
- `h_t` = the "memory" of what characters came before
- `y_t` = probability distribution over all possible characters
- `σ` = sigmoid activation function
- `softmax` = converts raw scores to probabilities (all sum to 1)

The LSTM's key innovation is its **cell state** — a conveyor belt that
carries information across long sequences without it degrading (the
"vanishing gradient" problem that plagued earlier RNNs).

#### Why Regex is Brittle

After Tesseract extracts text, we use **Regular Expressions (regex)** to
find PII patterns. For example:

```
Aadhaar:  (\d{4}[\s-]?\d{4}[\s-]?\d{4})    →  "1234 5678 9012"
PAN:      [A-Z]{5}[0-9]{4}[A-Z]             →  "ABCDE1234F"
```

**The problem**: Regex only matches PATTERNS, not MEANING.
- The number "1234 5678 9012" might be an Aadhaar number, or it might be
  a receipt total, a serial number, or random data.
- Regex can't tell the difference — it just sees digits.
- OCR errors (e.g., "O" misread as "0") break regex matches entirely.

This is why we upgrade to a VLM.

---

### 3.2 AI Pipeline: Florence-2 Vision-Language Model

#### What is a Vision-Language Model (VLM)?

A VLM is a neural network that can process BOTH images and text simultaneously.
Unlike Tesseract (which only does image → text), Florence-2 can:

- **See** the image (visual encoder)
- **Understand** text prompts (language decoder)
- **Ground** text to specific image regions (bounding box output)

#### The Architecture: Encoder-Decoder Transformer

```
┌──────────────────────────────────────────────────────────────┐
│                    FLORENCE-2 ARCHITECTURE                    │
│                                                              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐ │
│  │ IMAGE INPUT   │     │ TEXT PROMPT   │     │ OUTPUT       │ │
│  │ (document     │     │ "<OCR_WITH    │     │ "Name: Rahul │ │
│  │  photo)       │     │  _REGION>"   │     │  <loc_42>..."│ │
│  └──────┬───────┘     └──────┬───────┘     └──────▲───────┘ │
│         │                     │                     │         │
│         ▼                     │                     │         │
│  ┌──────────────┐            │                     │         │
│  │ DaViT Visual │            │                     │         │
│  │ Encoder      │            │                     │         │
│  │ (extracts    │            │                     │         │
│  │  features)   │            │                     │         │
│  └──────┬───────┘            │                     │         │
│         │                     │                     │         │
│         ▼                     ▼                     │         │
│  ┌─────────────────────────────────────────────────┤         │
│  │         MULTI-MODAL TRANSFORMER DECODER          │         │
│  │                                                  │         │
│  │  Cross-attention between image features          │         │
│  │  and text tokens produces output tokens          │         │
│  │  including special <loc_XXX> tokens that         │         │
│  │  encode bounding box coordinates.                │         │
│  └──────────────────────────────────────────────────┘         │
└──────────────────────────────────────────────────────────────┘
```

#### The Math: Self-Attention (The Core of Transformers)

The Transformer architecture is built on **Self-Attention**, which lets the
model decide which parts of the input are most relevant to each other.

Given input vectors, we compute three matrices:
- **Q** (Query): "What am I looking for?"
- **K** (Key): "What do I contain?"
- **V** (Value): "What information do I carry?"

```
Attention(Q, K, V) = softmax(Q · K^T / √d_k) · V
```

Where:
- `Q · K^T` = dot product measuring similarity between query and key
- `√d_k` = scaling factor (dimension of keys) to prevent huge values
- `softmax` = normalizes scores to probabilities
- The result is a weighted sum of values, where weights = attention scores

**In plain English**: For each word/patch, the model asks "which other
words/patches should I pay attention to?" and computes a weighted average.

#### How Florence-2 Outputs Bounding Boxes

This is the clever part. Florence-2 doesn't output coordinates as numbers.
Instead, it outputs special tokens like `<loc_42>` in its text output.

The vocabulary includes 1000 location tokens (`<loc_0>` to `<loc_999>`),
where each token represents a position on a 1000×1000 grid. The
post-processor converts these tokens to pixel coordinates:

```python
# Simplified example
pixel_x = (loc_token_id / 1000) * image_width
pixel_y = (loc_token_id / 1000) * image_height
```

A bounding box is encoded as four consecutive location tokens:
`<loc_x1><loc_y1><loc_x2><loc_y2>`

#### Why VLMs > Regex

| Feature | Regex | Florence-2 VLM |
|---------|-------|----------------|
| Understands context | ❌ No — matches patterns blindly | ✅ Yes — knows "1234 5678" near "Aadhaar" is PII |
| Handles OCR errors | ❌ Breaks on single wrong character | ✅ Doesn't need perfect text, "sees" the image directly |
| Gives bounding boxes | ❌ No — needs separate OCR step | ✅ Built-in — outputs coordinates alongside text |
| New PII types | ❌ Must write new regex rules | ✅ Just change the text prompt |
| Multilingual | ❌ Different patterns per language | ✅ Works across languages natively |

---

### 3.3 Inpainting: LaMa vs Black Boxes

#### What is Image Inpainting?

Inpainting is the task of filling in missing or damaged regions of an image
with plausible content. Think of it as "Photoshop's Content-Aware Fill"
but automated.

#### Legacy Approach: Black Boxes

```
Original: [Aadhaar: 1234 5678 9012]  →  Masked: [Aadhaar: ████████████]
```

Problems:
- Visually obvious that data was removed
- Destroys document layout
- No effort to match surrounding style

#### AI Approach: LaMa (Large Mask Inpainting)

LaMa, developed by Samsung Research, uses a neural network to fill masked
regions with content that matches the surrounding context.

**Key Innovation: Fourier Convolutions**

Standard convolutions have a fixed "receptive field" — they can only see
a small local patch (e.g., 3×3 or 5×5 pixels). For large masked regions,
the network can't see the global context (overall document layout, text
columns, background texture).

LaMa solves this with **Fourier Convolutions**:

```
Standard Conv:  sees 3×3 pixels → limited local context
Fourier Conv:   sees ENTIRE image → global context via frequency domain
```

The math (simplified):

```
1. Apply 2D FFT (Fast Fourier Transform) to the feature map:
   F = FFT2(feature_map)

2. Multiply by learnable weights in frequency domain:
   G = F ⊙ W

3. Transform back to spatial domain:
   result = IFFT2(G)
```

The Fourier Transform converts the image from "pixel space" to "frequency
space." In frequency space, global patterns (like repeating background
textures) become simple low-frequency components that the network can
easily replicate. This is why LaMa can fill large areas with
consistent texture.

#### Classical Fallbacks: OpenCV Telea & Navier-Stokes

For CPU-constrained systems, we also offer classical inpainting:

1. **Telea (2004)**: Fast Marching Method
   - Starts from the boundary of the masked region
   - Fills inward using weighted averages of nearby known pixels
   - Weight = 1/distance (closer pixels contribute more)

2. **Navier-Stokes**: Based on fluid dynamics
   - Treats color as a "fluid" that flows into the masked region
   - Uses the Navier-Stokes equations to propagate gradients
   - Better for smooth surfaces, but slower

---

## 4. Architecture Design Choices

### 4.1 Why Modular? The Monolith Problem

The original `app.py` was **615 lines** containing everything:
- UI layout
- OCR engine initialization
- Regex patterns
- Image processing
- PDF generation

**Problems with a monolith:**

1. **Can't test pieces independently**: You can't test regex patterns
   without loading Streamlit and Tesseract.

2. **Can't swap components**: Want to try a different OCR engine?
   You'd have to edit the same file that handles the UI.

3. **Hard to collaborate**: Two people can't work on the UI and the
   AI pipeline simultaneously without merge conflicts.

4. **Hard to understand**: A new developer must read all 615 lines
   to understand how any one feature works.

### 4.2 Directory Structure Rationale

```
src/
├── ai/          → AI models (changes when we upgrade models)
├── processing/  → Image/PDF I/O (rarely changes)
├── masking/     → Orchestration logic (the "brain")
├── ui/          → Streamlit frontend (changes often)
└── config/      → Settings & constants (single source of truth)
```

**The Dependency Rule**: Each layer can only import from layers BELOW it:

```
UI → Masking → Processing → Config
              → AI        → Config
```

The UI NEVER imports from AI directly. It only calls `MaskEngine.process()`.
This means you can completely rewrite the AI layer without touching the UI.

### 4.3 The Central Registry Pattern

In the old code, regex patterns were scattered across `mask_sensitive_data()`
and `create_masked_image()` — the same patterns duplicated in two places.

In the new code, all PII types are defined ONCE in `src/config/pii_categories.py`:

```python
PIICategory(
    key="mask_aadhaar",
    label="Aadhaar Numbers",              # Used by: sidebar checkboxes
    vlm_prompt="aadhaar number, UID",      # Used by: Florence-2 grounding
    regex_patterns=[r'(\d{4}\s?\d{4}...)'], # Used by: legacy Tesseract pipeline
)
```

**Benefit**: To add a new PII type (e.g., GST Number), you add ONE entry
to this list, and it automatically appears in:
- The sidebar checkboxes
- The AI pipeline's grounding prompt
- The legacy pipeline's regex matching
- The test assertions

This is called the **Single Source of Truth** principle.

---

## 5. Deployment Architecture

### 5.1 Docker & Containerization

#### What is Docker?

Docker packages your application and ALL its dependencies into a single
"container" that runs identically on any machine. Think of it as a
lightweight virtual machine.

**Why we need it**: Our tool depends on Python 3.12, PyTorch, OpenCV,
Tesseract, Poppler, and 15+ Python packages. Installing all of these
manually on every user's machine is error-prone. Docker eliminates
"but it works on my machine!" problems.

#### Our Multi-Stage Build

```dockerfile
# Stage 1: Install packages (big, ~2GB)
FROM python:3.12-slim AS builder
RUN pip install -r requirements.txt

# Stage 2: Copy only what we need (smaller, ~1.5GB)
FROM python:3.12-slim AS runtime
COPY --from=builder /install /usr/local
COPY src/ ./src/
```

**Why two stages?** The builder stage contains compilers, build tools,
and pip cache that aren't needed at runtime. By copying only the
installed packages to a fresh image, we save ~500MB.

#### Security Hardening

```dockerfile
RUN useradd -m -r appuser
USER appuser
```

We create a non-root user because if an attacker exploits a vulnerability
in our app, they'll have minimal system privileges. This is the
**Principle of Least Privilege**.

### 5.2 CI/CD Pipeline

**CI/CD** = Continuous Integration / Continuous Deployment.

Every time you push code to GitHub, automated pipelines run:

```
┌─── On Every Push ────────────────────────────────────────┐
│                                                          │
│  🧹 Ruff Linter          → Check code style & errors    │
│  🔍 CodeQL Analysis       → Find security vulnerabilities│
│  🔑 TruffleHog           → Scan for leaked secrets      │
│  🛡️ pip-audit            → Check for vulnerable packages │
│  🧪 pytest               → Run unit tests               │
│                                                          │
└──────────────────────────────────────────────────────────┘

┌─── On Version Tag (v2.0.0) ──────────────────────────────┐
│                                                          │
│  🐳 Docker Build          → Build production image       │
│  📦 GHCR Publish          → Push to GitHub Container     │
│                              Registry                    │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

#### What is CodeQL?

CodeQL is GitHub's semantic code analysis engine. Unlike a linter (which
checks syntax), CodeQL builds a **database** of your code's data flow
and queries it for security patterns like:

- SQL injection (not relevant here, but catches it in web apps)
- Path traversal (e.g., user input in file paths)
- Code injection (e.g., `eval()` on user input)

#### What is TruffleHog?

TruffleHog scans your Git history for accidentally committed secrets:
API keys, passwords, private keys. Even if you delete a secret in a
later commit, it's still in the Git history. TruffleHog finds it.

### 5.3 Zero-Trust Local Execution

**Zero Trust** is a security model that assumes no network, device, or
user can be trusted by default.

In our context:
- **No cloud APIs**: The old tool optionally sent documents to Google
  Cloud Vision. Our new tool processes EVERYTHING locally.
- **No data leaves the machine**: Images are processed in-memory and
  never written to disk (except when the user explicitly downloads).
- **No telemetry**: Streamlit's usage stats are disabled in Docker
  (`--browser.gatherUsageStats=false`).

Why this matters: Aadhaar numbers and PAN numbers are legally protected
under India's Aadhaar Act (2016) and IT Act (2000). Sending them to
external servers could violate data protection laws.

---

## 6. Glossary

| Term | Definition |
|------|-----------|
| **PII** | Personally Identifiable Information — data that can identify a specific person (Aadhaar, PAN, phone number) |
| **VLM** | Vision-Language Model — a neural network that processes both images and text |
| **Transformer** | A neural network architecture based on self-attention, used in GPT, BERT, Florence-2 |
| **Self-Attention** | A mechanism where each part of the input can "attend to" (focus on) every other part |
| **Bounding Box** | A rectangle defined by (x1, y1, x2, y2) coordinates that encloses a region of interest |
| **IoU** | Intersection over Union — a metric measuring how much two bounding boxes overlap (0.0 to 1.0) |
| **Inpainting** | Filling in missing/damaged regions of an image with plausible content |
| **FFT** | Fast Fourier Transform — converts signals from spatial/time domain to frequency domain |
| **LSTM** | Long Short-Term Memory — a recurrent neural network that can remember long-term patterns |
| **OCR** | Optical Character Recognition — converting images of text into machine-readable text |
| **Regex** | Regular Expression — a text pattern matching syntax (e.g., `\d{4}` matches 4 digits) |
| **Zero Trust** | A security model that trusts nothing by default and verifies everything |
| **CI/CD** | Continuous Integration / Continuous Deployment — automated testing and deployment |
| **GHCR** | GitHub Container Registry — a Docker image hosting service by GitHub |
| **CodeQL** | GitHub's semantic code analysis engine that finds security vulnerabilities |
| **Docker** | A platform for packaging applications into isolated containers |
| **Pydantic** | A Python library for data validation using type annotations |
| **EXIF** | Exchangeable Image File Format — metadata stored in image files (orientation, camera info) |
| **Softmax** | A function that converts a vector of numbers into probabilities that sum to 1 |
| **Sigmoid** | A function that maps any number to a value between 0 and 1: σ(x) = 1/(1+e^(-x)) |
| **DaViT** | Dual Attention Vision Transformer — the visual encoder used in Florence-2 |
| **Multi-Stage Build** | A Docker technique using multiple FROM statements to minimize final image size |

---

## Recommended Study Order

If you're reading this as a BCA student preparing for your project viva:

1. **Start with Section 2** (Data Flow) — understand the big picture
2. **Read Section 3.1** (Legacy Pipeline) — you probably already understand OCR + regex
3. **Read Section 3.2** (Florence-2) — this is the main upgrade, focus on the attention formula
4. **Read Section 3.3** (Inpainting) — understand why black boxes are bad
5. **Read Section 4** (Design Choices) — be ready to explain WHY you structured the code this way
6. **Skim Section 5** (Deployment) — know what Docker and CI/CD do, you don't need deep details

---

*This document was generated as part of the v2.0 architecture upgrade.
Last updated: April 2026.*
