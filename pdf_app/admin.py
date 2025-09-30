from django.contrib import admin
from .models import UploadedFile, ServiceRequest, SiteConfig

@admin.register(UploadedFile)
class UploadedFileAdmin(admin.ModelAdmin):
    list_display = ['original_name', 'uploaded_at', 'expires_at']
    list_filter = ['uploaded_at']

@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    list_display = ['email', 'status', 'delivery_method', 'created_at']
    list_filter = ['status', 'delivery_method']
    list_editable = ['status']

@admin.register(SiteConfig)
class SiteConfigAdmin(admin.ModelAdmin):
    list_display = ['updated_at']