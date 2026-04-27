from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.contrib import messages
from .models import prediction, UserProfile, DiseasePrediction
from .ml_service import predict_disease
import pickle
import numpy as np
import os
import random
from django.core.mail import send_mail
from django.conf import settings

# Load the ML model
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, 'recommender', 'ml', 'crop_recommendation_RF (1).pkl')
model = None
try:
    with open(MODEL_PATH, 'rb') as f:
        loaded = pickle.load(f)
        if isinstance(loaded, dict) and 'model' in loaded:
            model = loaded['model']
        else:
            model = loaded
except Exception as e:
    print(f"Error loading model: {e}")


def home(request):
    # Retrieve accurate real database metrics
    user_count = User.objects.filter(is_superuser=False).count()
    # Combine standard predictions and disease predictions for the total
    prediction_count = prediction.objects.count() + DiseasePrediction.objects.count()
    
    return render(request, "home.html", {'user_count': user_count, 'prediction_count': prediction_count})

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'signup.html')
            
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'signup.html')
            
        otp = str(random.randint(100000, 999999))
        request.session['signup_data'] = {
            'username': username,
            'email': email,
            'password': password,
            'otp': otp
        }
        
        send_mail(
            'Your Signup OTP Code',
            f'Your OTP for registration is {otp}. Do not share this code.',
            settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') and settings.EMAIL_HOST_USER else 'noreply@croprecommender.com',
            [email],
            fail_silently=False,
        )
        # Development Help: Show OTP on screen
        messages.success(request, f'DEVELOPER MODE: Your Signup OTP is {otp}')
        
        return redirect('verify_signup')
        
    return render(request, 'signup.html')

def verify_signup_view(request):
    if 'signup_data' not in request.session:
        return redirect('signup')
        
    if request.method == 'POST':
        user_otp = request.POST.get('otp')
        data = request.session['signup_data']
        
        if user_otp == data['otp']:
            user = User.objects.create_user(username=data['username'], email=data['email'], password=data['password'])
            UserProfile.objects.create(user=user)
            login(request, user)
            del request.session['signup_data']
            messages.success(request, 'Registration successful. Welcome!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid OTP. Please try again.')
            
    return render(request, 'verify_signup.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
        
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            otp = str(random.randint(100000, 999999))
            request.session['login_uid'] = user.id
            request.session['login_otp'] = otp
            
            recipient = user.email if user.email else 'test@example.com'
            try:
                send_mail(
                    'Your Login OTP Code',
                    f'Your OTP for secure login is {otp}.',
                    settings.EMAIL_HOST_USER if hasattr(settings, 'EMAIL_HOST_USER') and settings.EMAIL_HOST_USER else 'noreply@croprecommender.com',
                    [recipient],
                    fail_silently=False,
                )
            except Exception as e:
                print("Email sending failed:", e)
            
            # Development Help: Show OTP on screen
            messages.success(request, f'DEVELOPER MODE: Your Login OTP is {otp}')
                
            return redirect('verify_login')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'login.html')

def verify_login_view(request):
    if 'login_uid' not in request.session:
        return redirect('login')
        
    if request.method == 'POST':
        user_otp = request.POST.get('otp')
        
        if user_otp == request.session['login_otp']:
            user_id = request.session['login_uid']
            user = User.objects.get(id=user_id)
            login(request, user)
            del request.session['login_uid']
            del request.session['login_otp']
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('home')
        else:
            messages.error(request, 'Invalid OTP. Please try again.')
            
    return render(request, 'verify_login.html')

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out.')
    return redirect('home')

@login_required(login_url='login')
def predict_view(request):
    context = {}
    if request.method == 'POST':
        try:
            # Get values from form
            N = float(request.POST.get('N'))
            P = float(request.POST.get('P'))
            K = float(request.POST.get('K'))
            temperature = float(request.POST.get('temperature'))
            humidity = float(request.POST.get('humidity'))
            ph = float(request.POST.get('ph'))
            rainfall = float(request.POST.get('rainfall'))
            
            # Predict
            if model:
                features = np.array([[N, P, K, temperature, humidity, ph, rainfall]])
                predicted_crop = model.predict(features)[0]
                
                # Save to database
                pred_obj = prediction.objects.create(
                    user=request.user,
                    N=N,
                    P=P,
                    K=K,
                    temperature=temperature,
                    humidity=humidity,
                    ph=ph,
                    rainfall=rainfall,
                    predicted_label=predicted_crop
                )
                
                context['result'] = predicted_crop
                context['success'] = True
            else:
                messages.error(request, "Model is not loaded properly.")
                
        except ValueError:
            messages.error(request, "Please enter valid numeric values for all fields.")
        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
            
    return render(request, 'predict.html', context)

@login_required(login_url='login')
def detect_disease_view(request):
    if request.method == 'POST':
        if 'disease_image' not in request.FILES:
            messages.error(request, 'Please upload an image.')
            return redirect('detect_disease')
            
        image_file = request.FILES['disease_image']
        
        # Create DB record to save the image (needs empty prediction first)
        prediction_record = DiseasePrediction.objects.create(
            user=request.user,
            image=image_file,
            predicted_disease=""
        )
        
        try:
            # Predict
            pred_disease, conf_score = predict_disease(prediction_record.image.path)
            
            # Update record
            prediction_record.predicted_disease = pred_disease
            prediction_record.confidence_score = conf_score
            prediction_record.save()
            
            context = {
                'prediction': prediction_record,
            }
            return render(request, 'disease_result.html', context)
            
        except Exception as e:
            prediction_record.delete()
            messages.error(request, f"An error occurred during prediction: {str(e)}")
            return redirect('detect_disease')
            
    return render(request, 'detect_disease.html')

@login_required(login_url='login')
def history_view(request):
    user_predictions = prediction.objects.filter(user=request.user)
    disease_predictions = DiseasePrediction.objects.filter(user=request.user)
    return render(request, 'history.html', {
        'predictions': user_predictions,
        'disease_predictions': disease_predictions
    })

@login_required(login_url='login')
def profile_view(request):
    if request.method == 'POST':
        # update user details
        user = request.user
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.save()

        # Update phone number in UserProfile
        phone = request.POST.get('phone')
        profile, created = UserProfile.objects.get_or_create(user=user)
        if phone:
            profile.Phone = phone
        else:
            profile.Phone = None
        profile.save()

        messages.success(request, 'Your profile was successfully updated!')
        return redirect('profile')
    return render(request, 'profile.html')

from django.contrib.auth import update_session_auth_hash

@login_required(login_url='login')
def change_password_view(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not request.user.check_password(old_password):
            messages.error(request, 'Your old password was entered incorrectly.')
            return render(request, 'change_password.html')
            
        if new_password != confirm_password:
            messages.error(request, 'New passwords do not match.')
            return render(request, 'change_password.html')
            
        request.user.set_password(new_password)
        request.user.save()
        update_session_auth_hash(request, request.user)
        messages.success(request, 'Your password was successfully updated!')
        return redirect('home')
        
    return render(request, 'change_password.html')

def about_view(request):
    return render(request, 'about.html')

def terms_view(request):
    return render(request, 'terms.html')

def privacy_view(request):
    return render(request, 'privacy.html')

@staff_member_required
def admin_dashboard_data(request):
    # 1. Prediction counts by crop
    crop_stats = list(prediction.objects.values('predicted_label').annotate(total=Count('id')).order_by('-total'))
    
    # 2. Daily prediction activity (last 30 days of data points)
    daily_stats = list(prediction.objects.annotate(date=TruncDate('created_at'))
                      .values('date').annotate(total=Count('id')).order_by('date'))
    
    # 3. Disease detection breakdown
    disease_stats = list(DiseasePrediction.objects.values('predicted_disease').annotate(total=Count('id')).order_by('-total'))

    data = {
        'labels': [item['predicted_label'] for item in crop_stats],
        'counts': [item['total'] for item in crop_stats],
        'daily_labels': [str(item['date']) for item in daily_stats],
        'daily_counts': [item['total'] for item in daily_stats],
        'disease_labels': [item['predicted_disease'] for item in disease_stats],
        'disease_counts': [item['total'] for item in disease_stats],
    }
    return JsonResponse(data)
