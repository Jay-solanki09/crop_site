from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):                            
                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    Phone = models.BigIntegerField(blank=True, null=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username
     

class prediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE,related_name='predictions')
    N     = models.FloatField()
    P     = models.FloatField()
    K     = models.FloatField()
    temperature = models.FloatField()
    humidity    = models.FloatField()
    ph          = models.FloatField()
    rainfall    = models.FloatField()
    predicted_label = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True) 

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} ->{self.predicted_label}"
    
     
class DiseasePrediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='disease_predictions')
    image = models.ImageField(upload_to='disease_images/')
    predicted_disease = models.CharField(max_length=100)
    confidence_score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} -> {self.predicted_disease}"
