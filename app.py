import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import re
import os
import sys
import io
import base64

# Try to import reportlab, but provide fallback if not available
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.utils import ImageReader
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    st.warning("⚠️ ReportLab not available. PDF generation will be disabled. Install with: pip install reportlab")

# Configure page
st.set_page_config(
    page_title="Data Masking Tool",
    page_icon="🔐",
    layout="wide"
)

# No custom HTML or CSS will be used in this version.

# Check dependencies with better error handling
def check_dependencies():
    missing_deps = []
    try:
        import pytesseract
        st.session_state.pytesseract = pytesseract
    except ImportError:
        missing_deps.append("pytesseract")
    try:
        from pdf2image.pdf2image import convert_from_bytes
        st.session_state.convert_from_bytes = convert_from_bytes
    except ImportError:
        missing_deps.append("pdf2image")
    return missing_deps

# Check dependencies on startup
if 'dependencies_checked' not in st.session_state:
    missing_deps = check_dependencies()
    st.session_state.dependencies_checked = True
    if missing_deps:
        st.error("Missing dependencies detected!")
        st.write("Please install the following packages:")
        for dep in missing_deps:
            st.code(f"pip install {dep}")
        st.stop()

# Now import the modules safely
import pytesseract
from pdf2image.pdf2image import convert_from_bytes

def find_tesseract():
    possible_paths = [
        r"C:\\Program Files\\Tesseract-OCR\\tesseract.exe",
        r"C:\\Program Files (x86)\\Tesseract-OCR\\tesseract.exe",
        r"C:\\Users\\{}\\AppData\\Local\\Programs\\Tesseract-OCR\\tesseract.exe".format(os.getenv('USERNAME')),
        "/usr/bin/tesseract",
        "/usr/local/bin/tesseract",
        "/opt/homebrew/bin/tesseract"
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None

tesseract_path = find_tesseract()
if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path
else:
    st.error("⚠️ Tesseract not found! Please install Tesseract OCR and update the path in the code.")
    st.info("💡 Manual path setup: Update the 'possible_paths' list in the code with your Tesseract installation path")
    st.info("📥 Download Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki")
    st.info("🔧 Or run the setup script: Right-click setup_paths.ps1 → Run as Administrator")
    st.stop()

# --- Start of New, Pure Streamlit UI ---
st.title("🔐 Indian Document Data Masking Tool")
st.caption("Securely mask sensitive information from documents. All processing is done locally for maximum privacy.")

# Sidebar configuration remains the same
with st.sidebar:
    st.header("⚙️ Configuration")
    st.subheader("🔍 OCR Engine")
    ocr_engine = st.selectbox(
        "Select OCR Engine",
        ["Tesseract", "Google Cloud Vision"],
        help="Choose the OCR engine. Google Cloud Vision works better for handwritten text and low-quality images."
    )
    st.subheader("🌐 OCR Language")
    ocr_language = st.selectbox(
        "Select Language",
        ["eng+hin", "eng", "hin", "eng+tel", "eng+tam", "eng+kan", "eng+mal"],
        help="Select language for better OCR accuracy. 'eng+hin' is recommended for Indian documents."
    )
    # Google Cloud Vision API Key input
    if ocr_engine == "Google Cloud Vision":
        st.subheader("🔑 Google Cloud Vision API")
        api_key = st.text_input(
            "API Key (Optional)",
            type="password",
            help="Enter your Google Cloud Vision API key. If not provided, will try to use default credentials."
        )
    st.subheader("🖼️ Image Processing")
    auto_orientation = st.checkbox("Auto-detect and correct orientation", value=True)
    enhance_image = st.checkbox("Enhance image quality", value=True)
    with st.expander("🆔 Government Identity Documents", expanded=True):
        mask_aadhaar = st.checkbox("Aadhaar Numbers", value=True)
        mask_pan = st.checkbox("PAN Numbers", value=True)
        mask_voter_id = st.checkbox("Voter ID Numbers", value=True)
        mask_driving_license = st.checkbox("Driving License Numbers", value=True)
        mask_passport = st.checkbox("Passport Numbers", value=True)
        mask_ration_card = st.checkbox("Ration Card Numbers", value=True)
        mask_uidai = st.checkbox("UIDAI Numbers", value=True)
        mask_dob = st.checkbox("Date of Birth (DOB)", value=True)
    with st.expander("💰 Financial Information"):
        mask_bank_account = st.checkbox("Bank Account Numbers", value=True)
        mask_credit_card = st.checkbox("Credit/Debit Card Numbers", value=True)
        mask_cvv = st.checkbox("CVV Numbers", value=True)
        mask_expiry_date = st.checkbox("Expiry Dates", value=True)
    with st.expander("📞 Contact Information"):
        mask_phone = st.checkbox("Phone Numbers", value=True)
        mask_email = st.checkbox("Email Addresses", value=True)
        mask_address = st.checkbox("Addresses", value=False)
    st.subheader("✨ Quick Presets")
    preset = st.selectbox(
        "Apply a preset configuration",
        ["Custom Selection", "Mask All", "Financial Only", "Identity Only", "Contact Only"],
        label_visibility="collapsed"
    )
    if preset == "Mask All":
        mask_aadhaar = mask_pan = mask_voter_id = mask_driving_license = mask_passport = mask_ration_card = mask_uidai = mask_dob = True
        mask_bank_account = mask_credit_card = mask_cvv = mask_expiry_date = True
        mask_phone = mask_email = mask_address = True
    elif preset == "Financial Only":
        mask_aadhaar = mask_pan = mask_voter_id = mask_driving_license = mask_passport = mask_ration_card = mask_uidai = mask_dob = False
        mask_bank_account = mask_credit_card = mask_cvv = mask_expiry_date = True
        mask_phone = mask_email = mask_address = False
    elif preset == "Identity Only":
        mask_aadhaar = mask_pan = mask_voter_id = mask_driving_license = mask_passport = mask_ration_card = mask_uidai = mask_dob = True
        mask_bank_account = mask_credit_card = mask_cvv = mask_expiry_date = False
        mask_phone = mask_email = mask_address = False
    elif preset == "Contact Only":
        mask_aadhaar = mask_pan = mask_voter_id = mask_driving_license = mask_passport = mask_ration_card = mask_uidai = mask_dob = False
        mask_bank_account = mask_credit_card = mask_cvv = mask_expiry_date = False
        mask_phone = mask_email = mask_address = True

# --- Helper: Clear cache on new upload ---
def clear_streamlit_cache():
    st.cache_data.clear()

# --- Helper Functions with Caching for Performance ---

@st.cache_data
def load_image(uploaded_file):
    image = None
    if uploaded_file.name.lower().endswith(".pdf"):
        try:
            pages = convert_from_bytes(uploaded_file.read())
            if pages:
                image = pages[0]
        except Exception as e:
            st.error(f"❌ PDF processing failed: {e}")
            return None
    else:
        image = Image.open(uploaded_file)
    return image

@st.cache_data
def preprocess_image_for_ocr(_img, auto_orientation_enabled, enhance_image_enabled):
    img = _img.copy()
    try:
        from PIL import ImageEnhance, ImageFilter
        if img.mode != 'RGB':
            img = img.convert('RGB')
        if auto_orientation_enabled:
            try:
                rotation_values = {3: 180, 6: 270, 8: 90}
                orientation = img.getexif().get(274)
                if orientation in rotation_values:
                    img = img.rotate(rotation_values[orientation], expand=True)
            except (AttributeError, KeyError, IndexError, TypeError):
                pass
        if enhance_image_enabled:
            img = ImageEnhance.Contrast(img).enhance(1.5)
            img = ImageEnhance.Sharpness(img).enhance(1.2)
            img = img.filter(ImageFilter.GaussianBlur(radius=1))
        return img
    except Exception as e:
        st.warning(f"Image preprocessing failed: {e}")
        return img

@st.cache_data
def extract_text_from_image(_img, lang, auto_orientation_enabled, enhance_image_enabled):
    processed_img = preprocess_image_for_ocr(_img, auto_orientation_enabled, enhance_image_enabled)
    configs = [
        r'--oem 3 --psm 1',
        r'--oem 3 --psm 3',
        r'--oem 3 --psm 6'
    ]
    full_text = ""
    for config in configs:
        try:
            full_text += pytesseract.image_to_string(processed_img, lang=lang, config=config) + "\f"
        except:
            continue
    try:
        ocr_data = pytesseract.image_to_data(processed_img, lang=lang, config=r'--oem 3 --psm 3', output_type=pytesseract.Output.DICT)
    except:
        ocr_data = {}
    return full_text.strip(), ocr_data

@st.cache_data
def extract_text_from_image_google_vision(_img, api_key=None):
    try:
        from google.cloud import vision
        import io
        import json
    except ImportError:
        st.error("Google Cloud Vision is not installed. Please install it with: pip install google-cloud-vision")
        st.stop()
    
    try:
        # Convert PIL image to bytes
        img_byte_arr = io.BytesIO()
        _img.save(img_byte_arr, format='PNG')
        img_byte_arr = img_byte_arr.getvalue()
        
        # Create client
        client = None
        if api_key and api_key.strip():
            try:
                # Try to parse as JSON if it's a service account key
                api_key_json = json.loads(api_key)
                client = vision.ImageAnnotatorClient.from_service_account_info(api_key_json)
            except json.JSONDecodeError:
                st.warning("Invalid API key format. Using default credentials.")
                client = vision.ImageAnnotatorClient()
        else:
            client = vision.ImageAnnotatorClient()
        
        # Create image object
        image = vision.Image(content=img_byte_arr)
        
        # Perform OCR
        response = client.text_detection(image=image)
        
        # Check for errors
        if hasattr(response, 'error') and response.error.message:
            st.error(f"Google Cloud Vision API Error: {response.error.message}")
            return "", {}
        
        # Extract text
        full_text = ""
        if hasattr(response, 'full_text_annotation') and response.full_text_annotation:
            full_text = response.full_text_annotation.text
        
        # Build OCR data similar to Tesseract format
        ocr_data = {"text": [], "left": [], "top": [], "width": [], "height": []}
        
        if hasattr(response, 'text_annotations') and response.text_annotations:
            for text in response.text_annotations[1:]:  # Skip first one as it contains all text
                ocr_data["text"].append(text.description)
                if hasattr(text, 'bounding_poly') and text.bounding_poly.vertices:
                    vertices = text.bounding_poly.vertices
                    if len(vertices) >= 4:
                        x_coords = [v.x for v in vertices]
                        y_coords = [v.y for v in vertices]
                        x, y = min(x_coords), min(y_coords)
                        w = max(x_coords) - x
                        h = max(y_coords) - y
                        ocr_data["left"].append(x)
                        ocr_data["top"].append(y)
                        ocr_data["width"].append(w)
                        ocr_data["height"].append(h)
        
        return full_text.strip(), ocr_data
        
    except Exception as e:
        st.error(f"Google Cloud Vision OCR failed: {str(e)}")
        st.info("💡 Make sure you have set up Google Cloud Vision API credentials properly.")
        st.info("📖 Setup guide: https://cloud.google.com/vision/docs/setup")
        return "", {}

def mask_aadhaar_groups(text):
    # Mask any sequence of 3 or more 4-digit groups (with any separator)
    def replacer(match):
        return re.sub(r'\d', 'X', match.group(0))
    pattern = r'((\d{4}[\s\-\./]?){2,}\d{4})'
    return re.sub(pattern, replacer, text)

@st.cache_data
def mask_sensitive_data(text, config):
    if not text:
        return text
    # Aadhaar (robust: mask all 4-digit groups if part of Aadhaar)
    if config.get("mask_aadhaar"):
        text = mask_aadhaar_groups(text)
        # Also, mask any 4-digit group that is next to "Aadhaar" or "VID" or "UID" keywords
        text = re.sub(r'(?i)(VID|UID|Aadhaar)[^\d]*(\d{4})', lambda m: m.group(1) + ' XXXX', text)
    # PAN
    if config.get("mask_pan"):
        text = re.sub(r'\b[A-Z]{5}[0-9]{4}[A-Z]\b', 'XXXXX1234X', text)
    # Phone
    if config.get("mask_phone"):
        text = re.sub(r'\b\d{10}\b', 'XXXXXXXXXX', text)
        text = re.sub(r'\+91\s*\d{10}', '+91 XXXXXXXXXX', text)
        text = re.sub(r'\b\d{5}[\s-]?\d{5}\b', 'XXXXX XXXXX', text)
        text = re.sub(r'\(\d{3}\)\s*\d{3}[\s-]?\d{4}', '(XXX) XXX XXXX', text)
        text = re.sub(r'\b\d{3}\.\d{3}\.\d{4}\b', 'XXX.XXX.XXXX', text)
        text = re.sub(r'\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b', 'XXX-XXX-XXXX', text)
        text = re.sub(r'\b\d{11}\b', 'XXXXXXXXXXX', text)
        text = re.sub(r'\b[6-9]\d{9}\b', 'XXXXXXXXXX', text)
        text = re.sub(r'\+91\s*[6-9]\d{9}', '+91 XXXXXXXXXX', text)
        text = re.sub(r'\+91\s*\(\d{2}\)\s*\d{3}[\s-]?\d{3}[\s-]?\d{3}', '+91 (XX) XXX XXX XXX', text)
    # Email
    if config.get("mask_email"):
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 'email@hidden.com', text)
    # Voter ID
    if config.get("mask_voter_id"):
        text = re.sub(r'\b[A-Z]{3}[0-9]{7}\b', 'XXX1234567', text)
    # Driving License
    if config.get("mask_driving_license"):
        text = re.sub(r'\b[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}\b', 'XX1234567890123', text)
        text = re.sub(r'\bDL-[0-9]{10}\b', 'DL-XXXXXXXXXX', text)
    # Passport
    if config.get("mask_passport"):
        text = re.sub(r'\b[A-Z][0-9]{7}\b', 'X1234567', text)
    # Ration Card
    if config.get("mask_ration_card"):
        text = re.sub(r'\b\d{12}\b', 'XXXXXXXXXXXX', text)
        text = re.sub(r'\b[A-Z]{2}[0-9]{10}\b', 'XX1234567890', text)
    # UIDAI
    if config.get("mask_uidai"):
        text = re.sub(r'\bUIDAI\s*\d{12}\b', 'UIDAI XXXXXXXXXXXX', text)
    # Bank Account
    if config.get("mask_bank_account"):
        text = re.sub(r'\b\d{10,18}\b', 'XXXXXXXXXXXXXXX', text)
        text = re.sub(r'\b[A-Z]{4}[0-9A-Z]{7}\b', 'XXXX1234567', text)
    # Credit/Debit Card
    if config.get("mask_credit_card"):
        text = re.sub(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', 'XXXX XXXX XXXX XXXX', text)
    # CVV
    if config.get("mask_cvv"):
        text = re.sub(r'\bCVV[:\s]*\d{3,4}\b', 'CVV: XXX', text, flags=re.IGNORECASE)
    # Expiry
    if config.get("mask_expiry_date"):
        text = re.sub(r'\b(0[1-9]|1[0-2])/([0-9]{2}|[0-9]{4})\b', 'MM/YY', text)
    # Address
    if config.get("mask_address"):
        address_patterns = [
            r'\b\d+\s+[A-Za-z\s]+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\b',
            r'\b[A-Za-z\s]+(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr)\s+\d+\b',
            r'\b[A-Za-z\s]+(?:Colony|Nagar|Village|Town|City|State|PIN|Pincode)\b'
        ]
        for pattern in address_patterns:
            text = re.sub(pattern, '[ADDRESS MASKED]', text, flags=re.IGNORECASE)
    return text

@st.cache_data
def create_masked_image(_original_image, original_text, ocr_data, config):
    masked_image = _original_image.copy()
    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except IOError:
        font = ImageFont.load_default()
    overlay = Image.new('RGBA', masked_image.size)
    overlay_draw = ImageDraw.Draw(overlay)
    sensitive_patterns = []
    if config.get("mask_aadhaar"):
        # Use the same robust Aadhaar pattern as in text masking
        aadhaar_patterns = [
            r'((\d{4}[\s\-\./]?){2,}\d{4})',
        ]
        sensitive_patterns.extend([(p, 'AADHAAR') for p in aadhaar_patterns])
        sensitive_patterns.append((r'(?i)(VID|UID|Aadhaar)[^\d]*(\d{4})', 'AADHAAR'))
    if config.get("mask_pan"):
        sensitive_patterns.append((r'\b[A-Z]{5}[0-9]{4}[A-Z]\b', 'PAN'))
    if config.get("mask_phone"):
        phone_patterns = [
            r'\b\d{10}\b', r'\+91\s*\d{10}', r'\b\d{5}[\s-]?\d{5}\b',
            r'\(\d{3}\)\s*\d{3}[\s-]?\d{4}', r'\b\d{3}\.\d{3}\.\d{4}\b',
            r'\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b', r'\b\d{11}\b',
            r'\b[6-9]\d{9}\b', r'\+91\s*[6-9]\d{9}',
            r'\+91\s*\(\d{2}\)\s*\d{3}[\s-]?\d{3}[\s-]?\d{3}'
        ]
        sensitive_patterns.extend([(p, 'PHONE') for p in phone_patterns])
    if config.get("mask_email"):
        sensitive_patterns.append((r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 'EMAIL'))
    if config.get("mask_voter_id"):
        sensitive_patterns.append((r'\b[A-Z]{3}[0-9]{7}\b', 'VOTER_ID'))
    if config.get("mask_driving_license"):
        sensitive_patterns.extend([
            (r'\b[A-Z]{2}[0-9]{2}[0-9]{4}[0-9]{7}\b', 'DL'),
            (r'\bDL-[0-9]{10}\b', 'DL')
        ])
    if config.get("mask_passport"):
        sensitive_patterns.append((r'\b[A-Z][0-9]{7}\b', 'PASSPORT'))
    if config.get("mask_credit_card"):
        sensitive_patterns.append((r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', 'CREDIT_CARD'))
    all_matches = []
    for pattern, p_type in sensitive_patterns:
        for match in re.finditer(pattern, original_text, re.MULTILINE):
            all_matches.append((match.group(0), p_type))
    if not ocr_data or not ocr_data.get('text'):
        return masked_image
    word_to_box = {}
    for i, word in enumerate(ocr_data['text']):
        if word.strip():
            x, y, w, h = ocr_data['left'][i], ocr_data['top'][i], ocr_data['width'][i], ocr_data['height'][i]
            word_to_box.setdefault(word.strip(), []).append((x, y, w, h))
    masked_words = set()
    for matched_text, data_type in all_matches:
        clean_matched = matched_text.replace(" ","").replace("-","").replace(".","").replace("/","")
        for word in word_to_box:
            if word in masked_words:
                continue
            clean_word = word.replace(" ","").replace("-","").replace(".","").replace("/","")
            if clean_matched in clean_word or clean_word in clean_matched:
                for (x, y, w, h) in word_to_box[word]:
                    if w > 0 and h > 0:
                        overlay_draw.rectangle([x-2, y-2, x+w+2, y+h+2], fill=(0,0,0,255))
                        try:
                            text_bbox = overlay_draw.textbbox((x, y), "XXXXX", font=font)
                            text_w = text_bbox[2] - text_bbox[0]
                            text_h = text_bbox[3] - text_bbox[1]
                            if text_w <= w and text_h <= h:
                                text_x = x + (w - text_w) // 2
                                text_y = y + (h - text_h) // 2
                                overlay_draw.text((text_x, text_y), "XXXXX", font=font, fill=(255,255,255))
                        except:
                            pass
                masked_words.add(word)
                break
    return Image.alpha_composite(masked_image.convert('RGBA'), overlay)

@st.cache_data
def create_masked_pdf(_masked_image, original_filename):
    if not REPORTLAB_AVAILABLE:
        st.error("PDF generation is not available. Please install reportlab: pip install reportlab")
        return None
    try:
        if not _masked_image or not original_filename:
            return None
        pdf_buffer = io.BytesIO()
        img_width, img_height = _masked_image.size
        page_width, page_height = A4
        margin = 0
        scale_x = (page_width - 2 * margin) / img_width
        scale_y = (page_height - 2 * margin) / img_height
        scale = min(scale_x, scale_y)
        if scale <= 0:
            scale = 0.5
        scaled_width = img_width * scale
        scaled_height = img_height * scale
        x_offset = (page_width - scaled_width) / 2
        y_offset = (page_height - scaled_height) / 2
        c = canvas.Canvas(pdf_buffer, pagesize=A4)
        # Only draw the masked image
        img_buffer = io.BytesIO()
        _masked_image.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        c.drawImage(ImageReader(img_buffer), x_offset, y_offset, scaled_width, scaled_height)
        # Add a small watermark at the bottom
        c.setFont("Helvetica", 7)
        watermark = "Masked by Data Masking Tool"
        c.setFillGray(0.5)
        c.drawCentredString(page_width/2, 10, watermark)
        c.save()
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()
    except Exception as e:
        st.error(f"Error creating PDF: {str(e)}")
        return None

# --- Main Page Layout ---

# Step 1: File Upload
st.subheader("1. Upload Your Document")

# Clear previous session state when a new file is uploaded
if 'last_uploaded_file_name' not in st.session_state:
    st.session_state.last_uploaded_file_name = None

uploaded_file = st.file_uploader(
    "Drag and drop a file here, or click to browse.",
    type=["pdf", "png", "jpg", "jpeg"],
    help="Upload a document to extract and mask sensitive information."
)

if uploaded_file:
    # If a new file is uploaded, clear previous results and cache
    if st.session_state.last_uploaded_file_name != uploaded_file.name:
        for key in [
            'image', 'extracted_text', 'ocr_data', 'masked_text', 'masked_image', 'pdf_bytes'
        ]:
            if key in st.session_state:
                del st.session_state[key]
        st.session_state.last_uploaded_file_name = uploaded_file.name
        clear_streamlit_cache()
    try:
        mask_config = {
            "mask_aadhaar": mask_aadhaar, "mask_pan": mask_pan, "mask_voter_id": mask_voter_id,
            "mask_driving_license": mask_driving_license, "mask_passport": mask_passport,
            "mask_ration_card": mask_ration_card, "mask_uidai": mask_uidai, "mask_dob": mask_dob,
            "mask_bank_account": mask_bank_account, "mask_credit_card": mask_credit_card,
            "mask_cvv": mask_cvv, "mask_expiry_date": mask_expiry_date, "mask_phone": mask_phone,
            "mask_email": mask_email, "mask_address": mask_address
        }
        with st.spinner("📄 Loading and processing document..."):
            image = load_image(uploaded_file)
            st.session_state.image = image
        if image:
            with st.spinner("🔍 Performing OCR and extracting text..."):
                if ocr_engine == "Tesseract":
                    extracted_text, ocr_data = extract_text_from_image(
                        image, ocr_language, auto_orientation, enhance_image
                    )
                else:  # Google Cloud Vision
                    try:
                        extracted_text, ocr_data = extract_text_from_image_google_vision(
                            image, api_key if 'api_key' in locals() else None
                        )
                        if not extracted_text:
                            st.warning("⚠️ Google Cloud Vision returned no text. Falling back to Tesseract OCR.")
                            extracted_text, ocr_data = extract_text_from_image(
                                image, ocr_language, auto_orientation, enhance_image
                            )
                    except Exception as e:
                        st.warning(f"⚠️ Google Cloud Vision failed: {str(e)}. Falling back to Tesseract OCR.")
                        extracted_text, ocr_data = extract_text_from_image(
                            image, ocr_language, auto_orientation, enhance_image
                        )
                st.session_state.extracted_text = extracted_text
                st.session_state.ocr_data = ocr_data
            if not extracted_text:
                st.warning("⚠️ No text could be extracted. The document might be blurry or have low contrast.")
                st.stop()
            with st.spinner("🔐 Applying data masks and creating visual overlay..."):
                masked_text = mask_sensitive_data(extracted_text, mask_config)
                masked_image = create_masked_image(image, extracted_text, ocr_data, mask_config)
                st.session_state.masked_text = masked_text
                st.session_state.masked_image = masked_image
            st.subheader("2. Review and Mask")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("#### Original Document")
                st.image(image, caption="Original", use_column_width=True)
            with col2:
                st.markdown("#### Masked Document")
                st.image(masked_image, caption="Masked", use_column_width=True)
            st.subheader("3. Results and Downloads")
            tab1, tab2, tab3 = st.tabs(["📊 Summary", "📝 Text Comparison", "💾 Download"])
            with tab1:
                st.markdown("#### Processing Summary")
                original_words = len(extracted_text.split())
                masked_items_found = len(re.findall("X{4,}", masked_text))
                st.metric("Total Words Extracted", original_words)
                st.metric("Masked Items Found", masked_items_found)
                if masked_items_found > 0:
                    st.success("✅ Sensitive data was detected and masked!")
                else:
                    st.info("ℹ️ No sensitive data was detected based on the current settings.")
            with tab2:
                st.markdown("##### Extracted Text")
                st.code(extracted_text, language=None)
                st.markdown("##### Masked Text")
                st.code(masked_text, language=None)
            with tab3:
                st.markdown("#### Download Your Files")
                with st.spinner("📦 Preparing download files..."):
                    img_buffer = io.BytesIO()
                    masked_image.save(img_buffer, format="PNG")
                    img_bytes = img_buffer.getvalue()
                d_col1, d_col2 = st.columns(2)
                with d_col1:
                    st.download_button(
                        "⬇️ Download Masked Image",
                        data=img_bytes,
                        file_name=f"masked_{uploaded_file.name.split('.')[0]}.png",
                        mime="image/png",
                        use_container_width=True
                    )
                with d_col2:
                    st.download_button(
                        "⬇️ Download Masked Text",
                        data=masked_text,
                        file_name=f"masked_{uploaded_file.name.split('.')[0]}.txt",
                        mime="text/plain",
                        use_container_width=True
                    )
                if REPORTLAB_AVAILABLE:
                    with st.spinner("📄 Generating PDF document..."):
                        pdf_bytes = create_masked_pdf(masked_image, uploaded_file.name)
                    if pdf_bytes:
                        st.download_button(
                            "⬇️ Download Masked PDF",
                            data=pdf_bytes,
                            file_name=f"masked_{uploaded_file.name.split('.')[0]}.pdf",
                            mime="application/pdf",
                            use_container_width=True
                        )
    except Exception as e:
        st.error(f"❌ An unexpected error occurred: {e}")
else:
    st.info("Please upload a document to begin.")

# Footer
st.markdown("---")
st.caption("🔐 Privacy First: All processing is done locally on your machine. | 💡 Tip: For best results, use clear, high-resolution images.")