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
from .pdf_utils import merge_pdfs, split_pdf, pdf_to_docx, images_to_pdf, rotate_pdf_pages
from .utils import temp_file_response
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
            # Use a temporary directory to handle uploaded files
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_paths = []
                for file in uploaded_files:
                    temp_path = os.path.join(temp_dir, file.name)
                    with open(temp_path, 'wb+') as destination:
                        for chunk in file.chunks():
                            destination.write(chunk)
                    temp_paths.append(temp_path)
                
                # Merge PDFs
                merged_file_path = merge_pdfs(temp_paths, 'merged_document.pdf')
            
                # Serve the file (cleanup happens automatically after response is sent)
                return temp_file_response(merged_file_path, 'merged_document.pdf')
                
        except Exception as e:
            messages.error(request, f'Error merging PDFs: {str(e)}')
            return render(request, 'pdf_app/merge.html')
    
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
            
            # Serve the file (cleanup happens automatically after response is sent)
            return temp_file_response(split_file_path, f"split_{file_obj.original_name}")
                
        except ValueError:
            messages.error(request, 'Page numbers must be valid integers.')
            return render(request, 'pdf_app/split.html', {'file': file_obj})
        except Exception as e:
            messages.error(request, f'Error splitting PDF: {str(e)}')
            return render(request, 'pdf_app/split.html', {'file': file_obj})
    
    return render(request, 'pdf_app/split.html', {'file': file_obj})

@login_required
def pdf_to_docx_view(request, file_id):
    file_obj = get_object_or_404(UploadedFile, id=file_id)
    
    try:
        # Convert PDF to DOCX
        docx_file_path = pdf_to_docx(file_obj.file.path)

        # If conversion returns None, it means no text was found.
        if docx_file_path is None:
            return render(request, 'pdf_app/error.html', {
                'error_message': 'Could not extract any text from the PDF.',
                'file': file_obj
            })
        
        docx_filename = os.path.splitext(file_obj.original_name)[0] + '.docx'
        content_type = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        
        # Serve the file (cleanup happens automatically after response is sent)
        return temp_file_response(docx_file_path, docx_filename, content_type)
            
    except Exception as e:
        messages.error(request, f'Error converting PDF to DOCX: {str(e)}')
        return redirect('options', file_id=file_id)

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
            # Use a temporary directory to handle uploaded files
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_paths = []
                for file in uploaded_files:
                    temp_path = os.path.join(temp_dir, file.name)
                    with open(temp_path, 'wb+') as destination:
                        for chunk in file.chunks():
                            destination.write(chunk)
                    temp_paths.append(temp_path)

                # Convert images to PDF
                pdf_file_path = images_to_pdf(temp_paths, 'images_to_pdf.pdf')
                
                # Serve the file (cleanup happens automatically after response is sent)
                return temp_file_response(pdf_file_path, 'images_to_pdf.pdf')
                
        except Exception as e:
            messages.error(request, f'Error converting images to PDF: {str(e)}')
            return render(request, 'pdf_app/img_to_pdf.html')
    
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
            
            # Rotate PDF and get temporary file path
            rotated_file_path = rotate_pdf_pages(file_obj.file.path, rotation)
            rotated_filename = f"rotated_{file_obj.original_name}"
            
            # Serve the file (cleanup happens automatically after response is sent)
            return temp_file_response(rotated_file_path, rotated_filename)
            
        except ValueError:
            messages.error(request, 'Invalid rotation value.')
            return render(request, 'pdf_app/rotate.html', {'file': file_obj})
        except Exception as e:
            messages.error(request, f'Error rotating PDF: {str(e)}')
            return render(request, 'pdf_app/rotate.html', {'file': file_obj})
    
    return render(request, 'pdf_app/rotate.html', {'file': file_obj})