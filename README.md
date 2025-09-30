# Easecafe PDF Platform

A simple, cozy-themed Django web app for managing PDFs: upload, merge, split, rotate, and convert images to PDF. Includes a user dashboard, temporary file lifecycle, and basic site configuration via admin.

## Features
- Upload PDFs and images (JPG/PNG/GIF/BMP)
- Merge multiple PDFs into a single file
- Split a PDF by page range
- Rotate PDF pages (90/180/270)
- Convert images to a single PDF
- User authentication (login, signup) and dashboard
- Temporary file expiry and cleanup command
- Site configuration via admin: background image, About text, and social links

## Tech Stack
- Python 3.10+ (recommended)
- Django 4.x
- SQLite (default) or any configured DB
- Optional: PyPDF2 for rotate feature

## Project Structure
```
Easecafe/
  pdf_platform/
    manage.py
    pdf_app/
      models.py, views.py, urls.py, templates/, static/
    pdf_platform/
      settings.py, urls.py, wsgi.py, asgi.py
  static/
```

## Quickstart (Windows PowerShell)
```powershell
# 1) Navigate to the project root (this folder)
cd D:\Easecafe

# 2) Create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3) Install dependencies
pip install -r pdf_platform\requirements.txt

# 4) Apply migrations
cd pdf_platform
python manage.py migrate

# 5) Create a superuser (for admin access)
python manage.py createsuperuser

# 6) Run the development server
python manage.py runserver
```
The app will be available at `http://127.0.0.1:8000/`.

## Configuration
### Environment and settings
- Debug runs with default SQLite DB in `pdf_platform/db.sqlite3`.
- Ensure `pdf_platform/pdf_platform/settings.py` has `MEDIA_URL`, `MEDIA_ROOT`, and `STATIC_URL` configured. Example:
```python
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR.parent / 'static']  # optional global static folder
```
- Ensure media is served in development by adding this to `pdf_platform/pdf_platform/urls.py` when `DEBUG=True`:
```python
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # ... your routes ...
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
```

### Context processors
`pdf_app/context_processors.py` exposes `SITE_CFG` (from `SiteConfig`) to all templates. Confirm it is registered in `TEMPLATES[0]['OPTIONS']['context_processors']` in `settings.py`.

### Admin configuration (site content)
- Log in to `http://127.0.0.1:8000/admin/` with your superuser.
- Open `Site Config`:
  - Background image: used on the landing page hero and About image slot.
  - About text: optional longer description (currently not shown on the home page if you removed the section).
  - Social links: WhatsApp, Facebook, X.

## App URLs (high-level)
- Home: `name='home'` → `pdf_app/templates/pdf_app/home.html`
- Upload: `name='upload'` (requires login)
- Options (per file): `name='options'` (requires login)
- Merge: `name='merge'` (requires login)
- Split: `name='split'` (per file, requires login)
- Rotate: `name='rotate'` (per file, requires login)
- Images → PDF: `name='img_to_pdf'` (requires login)
- Dashboard: `name='dashboard'` (requires login)
- Login/Signup/Logout

Note: The navbar may hide some links (e.g., Images → PDF) even if the feature remains available at its route.

## Usage Notes
- Non-authenticated users can browse the home page. Most tools require login.
- After uploading a file, you’ll be redirected to the Options page to choose Split/Rotate/Convert operations.
- Temporary files auto-expire (24 hours by default) via `UploadedFile.expires_at`.

## Cleanup Expired Files
A management command `cleanup_files` is provided.
```powershell
cd pdf_platform
python manage.py cleanup_files
```
Schedule it periodically (e.g., Windows Task Scheduler) to keep storage clean.

## Adding the About Image
- Recommended: Upload via Admin → Site Config → Background image.
- The template reads `SITE_CFG.background_image.url`. Ensure `MEDIA_URL`/`MEDIA_ROOT` are correctly set and media is served in development.
- Alternatively, place an image in your static directory and reference it with `{% static %}` in templates.

## Requirements
Dependencies are pinned in `pdf_platform/requirements.txt`. Install with:
```bash
pip install -r pdf_platform/requirements.txt
```
If rotating PDFs fails, ensure `PyPDF2` is installed (it may already be in requirements). Some image-to-PDF conversions can require `Pillow`.

## Running Tests
```powershell
cd pdf_platform
python manage.py test
```

## Common Issues
- Image not displaying: verify `MEDIA_URL`/`MEDIA_ROOT`, debug media serving, and that `SiteConfig` has an uploaded image.
- Empty pages: ensure `base.html` includes a `{% block content %}` and child templates wrap content with `{% block content %}{% endblock %}` (already fixed in this codebase).
- Login required: Many tools are protected; log in first.

## License
MIT (or your preferred license). Update as needed. 