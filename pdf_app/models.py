from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth.models import User

class UploadedFile(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='uploaded_files')
    file = models.FileField(upload_to='uploads/')
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Files expire after 24 hours
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

class ServiceRequest(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='service_requests')
    file = models.ForeignKey(UploadedFile, on_delete=models.CASCADE)
    email = models.EmailField()
    description = models.TextField()
    delivery_method = models.CharField(max_length=20, choices=[
        ('pickup', 'Pickup from Cafe'),
        ('email', 'Send via Email')
    ])
    status = models.CharField(max_length=20, default='pending', choices=[
        ('pending', 'Pending'),
        ('completed', 'Completed')
    ])
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Auto-populate user from related file if missing
        if self.user is None and self.file_id and getattr(self.file, 'user_id', None):
            self.user = self.file.user
        super().save(*args, **kwargs)

class SiteConfig(models.Model):
    background_image = models.ImageField(upload_to='site/', null=True, blank=True)
    about_text = models.TextField(blank=True)
    whatsapp_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    x_url = models.URLField(blank=True, help_text='Link to X (formerly Twitter)')
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Site Configuration'

    @classmethod
    def get_solo(cls):
        obj = cls.objects.first()
        if obj is None:
            obj = cls.objects.create()
        return obj