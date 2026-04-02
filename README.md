# 🔐 Indian Document Data Masking Tool

> **AI-powered sensitive data detection and removal for Indian government documents.**
> Built with Florence-2 VLM, LaMa Inpainting, and Streamlit.

[![Security](https://github.com/yourusername/indian-document-data-masking/actions/workflows/security.yml/badge.svg)](https://github.com/yourusername/indian-document-data-masking/actions/workflows/security.yml)
[![Docker](https://github.com/yourusername/indian-document-data-masking/actions/workflows/docker-publish.yml/badge.svg)](https://github.com/yourusername/indian-document-data-masking/actions/workflows/docker-publish.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## ✨ What's New in v2.0

| Feature | v1.0 (Legacy) | v2.0 (AI-Powered) |
|---------|--------------|-------------------|
| **OCR Engine** | Tesseract (external binary) | Florence-2 VLM (pure Python) |
| **PII Detection** | Regex pattern matching | Contextual AI grounding |
| **Masking** | Black rectangles + XXXXX | LaMa AI inpainting |
| **Architecture** | 615-line monolith | 15+ modular files |
| **CI/CD** | None | CodeQL + Secret Scanning + Docker |
| **Dependencies** | Tesseract + Poppler binaries | Zero external binaries |

---

## 🚀 Quick Start

### Option 1: Run Locally (Recommended)

```bash
# Clone the repository
git clone https://github.com/yourusername/indian-document-data-masking.git
cd indian-document-data-masking

# Create virtual environment
python -m venv venv
venv\Scripts\activate    # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env

# Run the application
streamlit run src/ui/app.py
```

The app opens at **http://localhost:8501**

### Option 2: Docker

```bash
# Build and run
docker compose up --build

# Or manually
docker build -t data-masker .
docker run -p 8501:8501 data-masker
```

---

## 🧠 Two Masking Pipelines

### 🤖 AI Mode (Default)
- **Detection**: Florence-2 Vision-Language Model understands document context
- **Masking**: LaMa inpainting cleanly erases PII and fills with matching background
- **Speed**: ~5-10 seconds per image on CPU
- **First run**: Downloads ~500MB of model weights (cached for future use)

### 📐 Legacy Mode (Fallback)
- **Detection**: Tesseract OCR + regex patterns
- **Masking**: Black rectangles with XXXXX overlay
- **Speed**: ~2-3 seconds per image
- **Requires**: Tesseract OCR installed on system

Switch between modes using the sidebar toggle.

---

## 🎯 Supported PII Types

### 🆔 Government Identity Documents
- Aadhaar Numbers (12-digit UID/VID)
- PAN Card Numbers
- Voter ID (EPIC) Numbers
- Driving License Numbers
- Passport Numbers
- Ration Card Numbers
- UIDAI References
- Date of Birth

### 💰 Financial Information
- Bank Account Numbers
- Credit/Debit Card Numbers
- CVV Numbers
- Card Expiry Dates

### 📞 Contact Information
- Phone Numbers (Indian mobile)
- Email Addresses
- Physical Addresses (optional)

---

## 📁 Project Structure

```
indian-document-data-masking/
│
├── src/
│   ├── ai/                 # AI model layer
│   │   ├── vlm_detector.py    # Florence-2 PII detection
│   │   ├── inpainter.py       # LaMa/OpenCV inpainting
│   │   └── model_manager.py   # Model lifecycle management
│   │
│   ├── processing/         # Document processing layer
│   │   ├── image_processor.py # Image loading & preprocessing
│   │   ├── pdf_handler.py     # PDF ↔ Image conversion
│   │   └── pii_filter.py      # PII region filtering & merging
│   │
│   ├── masking/            # Masking orchestration layer
│   │   ├── mask_engine.py     # Main pipeline orchestrator
│   │   ├── legacy_masker.py   # Tesseract + Regex fallback
│   │   └── bbox_utils.py      # Bounding box utilities
│   │
│   ├── ui/                 # Streamlit UI layer
│   │   ├── app.py             # Main entry point
│   │   ├── sidebar.py         # Configuration panel
│   │   ├── results_view.py    # Results display & downloads
│   │   └── styles.py          # Custom CSS theming
│   │
│   └── config/             # Configuration layer
│       ├── settings.py        # Pydantic application settings
│       └── pii_categories.py  # PII type registry
│
├── tests/                  # Unit & integration tests
├── .github/workflows/      # CI/CD pipelines
├── SYSTEM_ARCHITECTURE.md  # Educational design document
├── Dockerfile              # Production container
├── docker-compose.yml      # Local dev orchestration
├── requirements.txt        # Python dependencies
└── pyproject.toml          # Project configuration
```

---

## ⚙️ Configuration

All settings can be configured via environment variables or `.env` file:

| Variable | Default | Description |
|----------|---------|-------------|
| `DEVICE` | `cpu` | Compute device (`cpu`, `cuda`, `auto`) |
| `VLM_MODEL_ID` | `microsoft/Florence-2-base` | Florence-2 model variant |
| `INPAINT_METHOD` | `telea` | Inpainting method (`lama`, `telea`, `navier-stokes`) |
| `DEFAULT_MASKING_MODE` | `ai` | Default pipeline (`ai`, `legacy`) |
| `DEFAULT_OCR_LANG` | `eng+hin` | Tesseract OCR language |
| `MAX_IMAGE_DIMENSION` | `2048` | Maximum image size for processing |

See [.env.example](.env.example) for all options.

---

## 🧪 Development

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/ -v

# Run linter
ruff check src/ tests/

# Auto-format code
ruff format src/ tests/

# Type checking
mypy src/ --ignore-missing-imports

# Security audit
pip-audit --strict
```

---

## 🔒 Security

- ✅ **Zero-Trust Local Processing** — No data leaves your machine
- ✅ **CodeQL Analysis** — Automated vulnerability scanning on every push
- ✅ **Secret Scanning** — TruffleHog prevents accidental key leaks
- ✅ **Dependency Auditing** — pip-audit checks for vulnerable packages
- ✅ **Non-Root Docker** — Container runs with minimal privileges
- ✅ **No Telemetry** — Streamlit usage stats disabled

---

## 📐 Architecture

For a deep dive into the technical architecture, AI concepts, and design
decisions, read the [System Architecture Guide](SYSTEM_ARCHITECTURE.md).

Topics covered:
- Step-by-step data flow from upload to download
- How Florence-2's self-attention maps bounding boxes
- How LaMa's Fourier convolutions enable inpainting
- Why we chose the modular directory structure
- Docker multi-stage builds and CI/CD pipeline design

---

## 🛠️ Troubleshooting

### AI models not downloading
```bash
# Check internet connection and HuggingFace access
python -c "from huggingface_hub import scan_cache_dir; print(scan_cache_dir())"
```

### Tesseract not found (Legacy Mode)
```bash
# Windows: Install from https://github.com/UB-Mannheim/tesseract/wiki
# Set path in .env: TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### Out of memory on CPU
```bash
# Use smaller model in .env:
VLM_MODEL_ID=microsoft/Florence-2-base
MAX_IMAGE_DIMENSION=1024
```

---

## 📜 License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [Florence-2](https://huggingface.co/microsoft/Florence-2-base) by Microsoft Research
- [LaMa](https://github.com/advimman/lama) by Samsung Research
- [Streamlit](https://streamlit.io/) for the web framework
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for legacy OCR

---

**Built with ❤️ as a BCA AI/ML project | 2026**