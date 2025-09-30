from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('upload/', views.upload, name='upload'),
    path('file/<int:file_id>/', views.options, name='options'),
    path('service/<int:file_id>/', views.service_request, name='service_request'),
    path('merge/', views.merge_view, name='merge'),
    path('split/<int:file_id>/', views.split_view, name='split'),
    path('pdf_to_doc/<int:file_id>/', views.pdf_to_docx_view, name='pdf_to_doc'),
    path('img_to_pdf/', views.img_to_pdf_view, name='img_to_pdf'),
    path('rotate/<int:file_id>/', views.rotate_pages_view, name='rotate'),
    path('login/', auth_views.LoginView.as_view(template_name='pdf_app/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('signup/', views.signup, name='signup'),
    path('dashboard/', views.dashboard, name='dashboard'),
]

