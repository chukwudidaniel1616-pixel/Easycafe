import os
from contextlib import contextmanager
from django.http import FileResponse

@contextmanager
def temp_file_response(file_path, attachment_filename, content_type=None):
    """
    A context manager to handle serving and then deleting a temporary file.
    
    Yields a Django FileResponse. The temporary file at `file_path` is
    deleted upon exiting the context.
    """
    try:
        response = FileResponse(open(file_path, 'rb'), as_attachment=True, filename=attachment_filename)
        if content_type:
            response['Content-Type'] = content_type
        yield response
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)