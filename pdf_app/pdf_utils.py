from PyPDF2 import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from docx import Document
from PIL import Image
import io
import os
import tempfile


def merge_pdfs(pdf_file_paths, output_filename='merged.pdf'):
    """Merge multiple PDF files given by paths and return temp file path."""
    writer = PdfWriter()
    for pdf_path in pdf_file_paths:
        # Use a 'with' statement to ensure the reader is closed properly
        with open(pdf_path, 'rb') as f:
            reader = PdfReader(f)
            writer.append_pages_from_reader(reader)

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
    if not image_file_paths or not isinstance(image_file_paths, list):
        raise ValueError("Input must be a list of image file paths")

    # Verify files exist
    for path in image_file_paths:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Image file not found: {path}")

    # Create temporary PDF
    tmp_fd, tmp_path = tempfile.mkstemp(suffix='.pdf')
    os.close(tmp_fd)  # Close file descriptor

    try:
        # Create PDF canvas
        c = canvas.Canvas(tmp_path, pagesize=letter)
        
        for img_path in image_file_paths:
            try:
                # Open and process image
                img = Image.open(img_path)
                
                # Convert to RGB if necessary
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Get image dimensions
                img_width, img_height = img.size
                
                # Scale image to fit on page while maintaining aspect ratio
                aspect = img_width / float(img_height)
                if aspect > 1:
                    # Landscape
                    width = min(img_width, letter[0] - 40)
                    height = width / aspect
                else:
                    # Portrait
                    height = min(img_height, letter[1] - 40)
                    width = height * aspect

                # Center image on page
                x = (letter[0] - width) / 2
                y = (letter[1] - height) / 2

                # Draw image
                c.drawImage(ImageReader(img), x, y, width=width, height=height)
                c.showPage()
                
                img.close()
                
            except Exception as e:
                print(f"Error processing image {img_path}: {e}")
                continue

        c.save()
        
        # Verify PDF was created successfully
        if os.path.getsize(tmp_path) == 0:
            raise ValueError("Failed to create PDF - output file is empty")
            
        return tmp_path

    except Exception as e:
        # Clean up temporary file if something goes wrong
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise Exception(f"Failed to create PDF: {str(e)}")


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