# pdf_app/views.py
import os
import zipfile
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, FileResponse, Http404
from django.contrib import messages
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from .models import UploadedFile, ServiceRequest
from .pdf_utils import merge_pdfs, split_pdf, pdf_to_docx, images_to_pdf
import tempfile

def home(request):
    return render(request, 'pdf_app/home.html')

@login_required
def upload(request):
    if request.method == 'POST':
        uploaded_file = request.FILES.get('file')
        
        if not uploaded_file:
            messages.error(request, 'No file was uploaded.')
            return render(request, 'pdf_app/upload.html')
        
        # Basic file validation
        max_size = 50 * 1024 * 1024  # 50MB
        allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png', '.gif', '.bmp']
        
        if uploaded_file.size > max_size:
            messages.error(request, f'File size too large. Maximum allowed size is {max_size // (1024*1024)}MB.')
            return render(request, 'pdf_app/upload.html')
        
        file_extension = os.path.splitext(uploaded_file.name)[1].lower()
        if file_extension not in allowed_extensions:
            messages.error(request, f'Invalid file type. Allowed types: {", ".join(allowed_extensions)}')
            return render(request, 'pdf_app/upload.html')
        
        # Check MIME type for extra security
        content_type = uploaded_file.content_type
        allowed_mimes = [
            'application/pdf', 'image/jpeg', 'image/jpg', 'image/png', 
            'image/gif', 'image/bmp'
        ]
        
        if content_type not in allowed_mimes:
            messages.error(request, 'Invalid file format detected.')
            return render(request, 'pdf_app/upload.html')
        
        try:
            file_obj = UploadedFile.objects.create(
                user=request.user,
                file=uploaded_file,
                original_name=uploaded_file.name,
                expires_at=timezone.now() + timedelta(hours=24)
            )
            messages.success(request, 'File uploaded successfully!')
            return redirect('options', file_id=file_obj.id)
            
        except Exception as e:
            messages.error(request, f'Error uploading file: {str(e)}')
            return render(request, 'pdf_app/upload.html')
    
    return render(request, 'pdf_app/upload.html')

@login_required
def options(request, file_id):
    try:
        file_obj = get_object_or_404(UploadedFile, id=file_id)
        
        # Check if file has expired
        if timezone.now() > file_obj.expires_at:
            messages.error(request, 'File has expired. Please upload again.')
            file_obj.delete()
            return redirect('upload')
            
        return render(request, 'pdf_app/options.html', {'file': file_obj})
        
    except Exception as e:
        messages.error(request, f'Error accessing file: {str(e)}')
        return redirect('upload')

@login_required
def service_request(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id)
    
    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        description = request.POST.get('description', '').strip()
        delivery_method = request.POST.get('delivery_method', 'email')
        
        if not email or not description:
            messages.error(request, 'Email and description are required.')
            return render(request, 'pdf_app/service_request.html', {'file': file_obj})
        
        # Basic email validation
        if '@' not in email or '.' not in email:
            messages.error(request, 'Please enter a valid email address.')
            return render(request, 'pdf_app/service_request.html', {'file': file_obj})
        
        try:
            ServiceRequest.objects.create(
                user=request.user,
                file=file_obj,
                email=email,
                description=description,
                delivery_method=delivery_method,
                status='pending'
            )
            messages.success(request, 'Service request submitted successfully! You will be contacted soon.')
            return render(request, 'pdf_app/success.html')
            
        except Exception as e:
            messages.error(request, f'Error submitting request: {str(e)}')
            return render(request, 'pdf_app/service_request.html', {'file': file_obj})
    
    return render(request, 'pdf_app/service_request.html', {'file': file_obj})


def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('dashboard')
    else:
        form = UserCreationForm()
    return render(request, 'pdf_app/signup.html', {'form': form})

@login_required
@never_cache
def dashboard(request):
    files = UploadedFile.objects.filter(user=request.user).order_by('-uploaded_at')
    requests_qs = ServiceRequest.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'pdf_app/dashboard.html', {
        'files': files,
        'requests': requests_qs,
    })

@login_required
def merge_view(request):
    if request.method == 'POST':
        uploaded_files = request.FILES.getlist('files')
        
        if len(uploaded_files) < 2:
            messages.error(request, 'Please select at least 2 PDF files to merge.')
            return render(request, 'pdf_app/merge.html')
        
        # Validate all files are PDFs
        for file in uploaded_files:
            if not file.name.lower().endswith('.pdf') or file.content_type != 'application/pdf':
                messages.error(request, 'All files must be PDF format.')
                return render(request, 'pdf_app/merge.html')
        
        try:
            # Save files temporarily
            temp_files = []
            for file in uploaded_files:
                temp_file = UploadedFile.objects.create(
                    file=file,
                    original_name=file.name,
                    expires_at=timezone.now() + timedelta(hours=1)  # Shorter expiry for temp files
                )
                temp_files.append(temp_file.file.path)
            
            # Merge PDFs
            merged_file_path = merge_pdfs(temp_files, 'merged_document.pdf')
            
            # Return merged file
            with open(merged_file_path, 'rb') as merged_file:
                response = HttpResponse(merged_file.read(), content_type='application/pdf')
                response['Content-Disposition'] = 'attachment; filename="merged_document.pdf"'
                return response
                
        except Exception as e:
            messages.error(request, f'Error merging PDFs: {str(e)}')
            return render(request, 'pdf_app/merge.html')
        finally:
            # Cleanup temp files
            try:
                if 'merged_file_path' in locals() and os.path.exists(merged_file_path):
                    os.remove(merged_file_path)
            except:
                pass
    
    return render(request, 'pdf_app/merge.html')

@login_required
def split_view(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id)
    
    if request.method == 'POST':
        start_page = request.POST.get('start_page')
        end_page = request.POST.get('end_page')
        
        if not start_page or not end_page:
            messages.error(request, 'Please specify both start and end page numbers.')
            return render(request, 'pdf_app/split.html', {'file': file_obj})
        
        try:
            start_page = int(start_page)
            end_page = int(end_page)
            
            if start_page < 1 or end_page < 1 or start_page > end_page:
                messages.error(request, 'Invalid page range. Start page must be less than or equal to end page.')
                return render(request, 'pdf_app/split.html', {'file': file_obj})
            
            # Split PDF
            split_file_path = split_pdf(file_obj.file.path, start_page, end_page)
            
            # Return split file
            with open(split_file_path, 'rb') as split_file:
                response = HttpResponse(split_file.read(), content_type='application/pdf')
                response['Content-Disposition'] = f'attachment; filename="split_{file_obj.original_name}"'
                return response
                
        except ValueError:
            messages.error(request, 'Page numbers must be valid integers.')
            return render(request, 'pdf_app/split.html', {'file': file_obj})
        except Exception as e:
            messages.error(request, f'Error splitting PDF: {str(e)}')
            return render(request, 'pdf_app/split.html', {'file': file_obj})
        finally:
            # Cleanup temp files
            try:
                if 'split_file_path' in locals() and os.path.exists(split_file_path):
                    os.remove(split_file_path)
            except:
                pass
    
    return render(request, 'pdf_app/split.html', {'file': file_obj})

@login_required
def pdf_to_docx_view(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id)
    
    try:
        # Convert PDF to DOCX
        docx_file_path = pdf_to_docx(file_obj.file.path)
        
        # Return DOCX file
        with open(docx_file_path, 'rb') as docx_file:
            response = HttpResponse(
                docx_file.read(),
                content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            )
            docx_filename = os.path.splitext(file_obj.original_name)[0] + '.docx'
            response['Content-Disposition'] = f'attachment; filename="{docx_filename}"'
            return response
            
    except Exception as e:
        messages.error(request, f'Error converting PDF to DOCX: {str(e)}')
        return redirect('options', file_id=file_id)
    finally:
        # Cleanup temp files
        try:
            if 'docx_file_path' in locals() and os.path.exists(docx_file_path):
                os.remove(docx_file_path)
        except:
            pass

@login_required
def img_to_pdf_view(request):
    if request.method == 'POST':
        uploaded_files = request.FILES.getlist('files')
        
        if not uploaded_files:
            messages.error(request, 'Please select at least one image file.')
            return render(request, 'pdf_app/img_to_pdf.html')
        
        # Validate all files are images
        allowed_image_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/bmp']
        for file in uploaded_files:
            if file.content_type not in allowed_image_types:
                messages.error(request, 'All files must be valid image formats (JPG, PNG, GIF, BMP).')
                return render(request, 'pdf_app/img_to_pdf.html')
        
        try:
            # Save images temporarily
            temp_files = []
            for file in uploaded_files:
                temp_file = UploadedFile.objects.create(
                    file=file,
                    original_name=file.name,
                    expires_at=timezone.now() + timedelta(hours=1)
                )
                temp_files.append(temp_file.file.path)
            
            # Convert images to PDF
            pdf_file_path = images_to_pdf(temp_files, 'images_to_pdf.pdf')
            
            # Return PDF file
            with open(pdf_file_path, 'rb') as pdf_file:
                response = HttpResponse(pdf_file.read(), content_type='application/pdf')
                response['Content-Disposition'] = 'attachment; filename="images_to_pdf.pdf"'
                return response
                
        except Exception as e:
            messages.error(request, f'Error converting images to PDF: {str(e)}')
            return render(request, 'pdf_app/img_to_pdf.html')
        finally:
            # Cleanup temp files
            try:
                if 'pdf_file_path' in locals() and os.path.exists(pdf_file_path):
                    os.remove(pdf_file_path)
            except:
                pass
    
    return render(request, 'pdf_app/img_to_pdf.html')

@login_required
def rotate_pages_view(request, file_id):
    """New feature: Rotate PDF pages"""
    file_obj = get_object_or_404(UploadedFile, id=file_id)
    
    if request.method == 'POST':
        rotation = request.POST.get('rotation', '90')
        
        try:
            rotation = int(rotation)
            if rotation not in [90, 180, 270]:
                messages.error(request, 'Invalid rotation value. Choose 90, 180, or 270 degrees.')
                return render(request, 'pdf_app/rotate.html', {'file': file_obj})
            
            # Import PyPDF2 for rotation
            try:
                from PyPDF2 import PdfReader, PdfWriter
            except ImportError:
                messages.error(request, 'PDF rotation feature requires PyPDF2. Please install it.')
                return redirect('options', file_id=file_id)
            
            # Rotate PDF pages
            reader = PdfReader(file_obj.file.path)
            writer = PdfWriter()
            
            for page in reader.pages:
                rotated_page = page.rotate(rotation)
                writer.add_page(rotated_page)
            
            # Save rotated PDF
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
                writer.write(temp_file)
                temp_file_path = temp_file.name
            
            # Return rotated file
            with open(temp_file_path, 'rb') as rotated_file:
                response = HttpResponse(rotated_file.read(), content_type='application/pdf')
                rotated_filename = f"rotated_{file_obj.original_name}"
                response['Content-Disposition'] = f'attachment; filename="{rotated_filename}"'
                return response
                
        except ValueError:
            messages.error(request, 'Invalid rotation value.')
            return render(request, 'pdf_app/rotate.html', {'file': file_obj})
        except Exception as e:
            messages.error(request, f'Error rotating PDF: {str(e)}')
            return render(request, 'pdf_app/rotate.html', {'file': file_obj})
        finally:
            # Cleanup temp files
            try:
                if 'temp_file_path' in locals() and os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
            except:
                pass
    
    return render(request, 'pdf_app/rotate.html', {'file': file_obj})