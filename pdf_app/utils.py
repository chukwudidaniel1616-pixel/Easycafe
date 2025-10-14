import os
from django.http import FileResponse

class TemporaryFileResponse(FileResponse):
    """
    A FileResponse subclass that deletes the file after it's been sent.
    """
    def __init__(self, *args, file_to_delete=None, **kwargs):
        self.file_to_delete = file_to_delete
        super().__init__(*args, **kwargs)
    
    def close(self):
        super().close()
        # Delete the temporary file after the response has been sent
        if self.file_to_delete and os.path.exists(self.file_to_delete):
            try:
                os.remove(self.file_to_delete)
            except (PermissionError, OSError):
                # On Windows, sometimes we need a small delay
                import time
                time.sleep(0.1)
                try:
                    if os.path.exists(self.file_to_delete):
                        os.remove(self.file_to_delete)
                except:
                    pass  # If we still can't delete, let it be cleaned up by OS


def temp_file_response(file_path, attachment_filename, content_type=None):
    """
    Create a FileResponse that will delete the temporary file after serving it.
    
    Returns a TemporaryFileResponse that handles cleanup automatically.
    """
    file_handle = open(file_path, 'rb')
    response = TemporaryFileResponse(
        file_handle, 
        as_attachment=True, 
        filename=attachment_filename,
        file_to_delete=file_path
    )
    if content_type:
        response['Content-Type'] = content_type
    return response