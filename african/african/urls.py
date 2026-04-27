# africanjungleexplorer/africanjungleexplorer/urls.py (complete fixed version)
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import UserCreationForm
from django.views.generic import CreateView
from django.views.generic.base import RedirectView  # Add this import

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('api.urls')),
 
    
    # Explicit login view with success_url
    path('login/', auth_views.LoginView.as_view(
        template_name='registration/login.html',
        redirect_authenticated_user=True,
        success_url='/'
    ), name='login'),
    
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    path('register/', CreateView.as_view(
        template_name='registration/register.html',
        form_class=UserCreationForm,
        success_url='/'
    ), name='register'),
    
    # Redirect any /accounts/profile/ to home (fix for default redirect)
    path('accounts/profile/', RedirectView.as_view(url='/', permanent=False)),
]




urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)