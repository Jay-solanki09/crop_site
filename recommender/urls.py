from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('predict/', views.predict_view, name='predict'),
    path('detect-disease/', views.detect_disease_view, name='detect_disease'),
    path('history/', views.history_view, name='history'),
    path('profile/', views.profile_view, name='profile'),
    path('change-password/', views.change_password_view, name='change_password'),
    path('verify-signup/', views.verify_signup_view, name='verify_signup'),
    path('verify-login/', views.verify_login_view, name='verify_login'),
    path('about/', views.about_view, name='about'),
    path('terms/', views.terms_view, name='terms'),
    path('privacy/', views.privacy_view, name='privacy'),
    path('admin-dashboard-data/', views.admin_dashboard_data, name='admin_dashboard_data'),
]