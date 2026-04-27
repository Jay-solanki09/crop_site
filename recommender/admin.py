from django.contrib import admin
from .models import prediction, DiseasePrediction, UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'Phone')
    search_fields = ('user__username', 'Phone')

@admin.register(prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ('user', 'predicted_label', 'created_at', 'N', 'P', 'K')
    list_filter = ('created_at', 'predicted_label')
    search_fields = ('user__username', 'predicted_label')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

@admin.register(DiseasePrediction)
class DiseasePredictionAdmin(admin.ModelAdmin):
    list_display = ('user', 'predicted_disease', 'confidence_score', 'created_at')
    list_filter = ('created_at', 'predicted_disease')
    search_fields = ('user__username', 'predicted_disease')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
