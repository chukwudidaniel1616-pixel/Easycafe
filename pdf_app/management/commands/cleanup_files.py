from django.core.management.base import BaseCommand
from django.utils import timezone
from pdf_app.models import UploadedFile
import os

class Command(BaseCommand):
    def handle(self, *args, **options):
        expired_files = UploadedFile.objects.filter(expires_at__lte=timezone.now())
        count = 0
        for file_obj in expired_files:
            if os.path.exists(file_obj.file.path):
                os.remove(file_obj.file.path)
            file_obj.delete()
            count += 1
        self.stdout.write(f'Deleted {count} expired files')