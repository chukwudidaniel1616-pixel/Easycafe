from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from docx import Document
from PIL import Image
import io
import os
import tempfile


def merge_pdfs(pdf_file_paths, output_filename='merged.pdf'):
    """Merge multiple PDF files given by paths and return temp file path."""
    writer = PdfWriter()
    for pdf_path in pdf_file_paths:
        reader = PdfReader(pdf_path)
        for page in reader.pages:
            writer.add_page(page)

    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        writer.write(tmp)
        tmp_path = tmp.name

    return tmp_path


def split_pdf(pdf_file_path, start_page, end_page):
    """Split PDF (by path) into specific page range, return temp file path."""
    reader = PdfReader(pdf_file_path)
    writer = PdfWriter()

    for page_num in range(start_page - 1, min(end_page, len(reader.pages))):
        writer.add_page(reader.pages[page_num])

    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        writer.write(tmp)
        tmp_path = tmp.name

    return tmp_path


def pdf_to_docx(pdf_file_path):
    """Convert PDF (by path) to DOCX; returns temp .docx file path or None if no text is found."""
    import re
    reader = PdfReader(pdf_file_path)
    doc = Document()
    total_text_found = ""

    for page_num, page in enumerate(reader.pages):
        try:
            text = page.extract_text()
            if text and text.strip():
                clean_text = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
                total_text_found += clean_text
                if clean_text.strip():
                    doc.add_paragraph(clean_text)
        except Exception:
            # Silently ignore pages that fail to extract, but don't stop the process
            pass

    # If no text was found across all pages, return None to indicate failure
    if not total_text_found.strip():
        return None

    with tempfile.NamedTemporaryFile(delete=False, suffix='.docx') as tmp:
        doc.save(tmp.name)
        tmp_path = tmp.name

    return tmp_path


def images_to_pdf(image_file_paths, output_filename='images.pdf'):
    """Convert images (by paths) to a single PDF; returns temp file path."""
    images = []
    for img_path in image_file_paths:
        img = Image.open(img_path)
        if img.mode != 'RGB':
            img = img.convert('RGB')
        images.append(img)

    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        if images:
            images[0].save(tmp, format='PDF', save_all=True, append_images=images[1:])
        # Get the path before the file is closed by the 'with' statement
        tmp_path = tmp.name

    # Close PIL images
    for img in images:
        try:
            img.close()
        except Exception:
            pass

    return tmp_path


def rotate_pdf_pages(pdf_file_path, rotation):
    """Rotate all pages in a PDF and return a temporary file path."""
    try:
        from PyPDF2 import PdfReader, PdfWriter
    except ImportError:
        raise RuntimeError("PyPDF2 is required for PDF rotation.")

    reader = PdfReader(pdf_file_path)
    writer = PdfWriter()

    for page in reader.pages:
        rotated_page = page.rotate(rotation)
        writer.add_page(rotated_page)

    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        writer.write(tmp)
        tmp_path = tmp.name
    
    return tmp_path