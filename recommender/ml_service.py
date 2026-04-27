import base64
import requests
from django.conf import settings

def predict_disease(image_path):
    """
    Calls the Plant.id Health Assessment API to detect diseases from the image.
    
    Args:
        image_path (str): The absolute path to the uploaded image.
        
    Returns:
        tuple: (predicted_disease (str), confidence_score (float))
    """
    
    api_key = getattr(settings, 'PLANT_ID_API_KEY', None)
    
    if not api_key or api_key == 'ENTER_YOUR_PLANT_ID_API_KEY_HERE':
        raise ValueError("Plant.id API key is missing. Please configure PLANT_ID_API_KEY in your crop_site/settings.py file.")

    # Convert the image to a base64 string
    with open(image_path, "rb") as image_file:
        encoded_string = base64.b64encode(image_file.read()).decode("ascii")

    url = "https://plant.id/api/v3/health_assessment"

    payload = {
        "images": [encoded_string]
    }
    
    headers = {
        "Api-Key": api_key,
        "Content-Type": "application/json"
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        
        if response.status_code not in (200, 201):
            raise Exception(f"API Error ({response.status_code}): {response.text}")

        data = response.json()
        
        # Parse Response
        health_assessment = data.get('result', {}).get('is_healthy', {})
        is_healthy = health_assessment.get('binary', False)
        healthy_probability = health_assessment.get('probability', 0)
        
        # If highly probable to be healthy
        if is_healthy and healthy_probability > 0.8:
            return "Healthy Leaf", round(healthy_probability * 100, 2)
            
        diseases = data.get('result', {}).get('disease', {}).get('suggestions', [])
        
        if diseases:
            top_disease = diseases[0]
            disease_name = top_disease.get('name', 'Unknown Disease').capitalize()
            probability = top_disease.get('probability', 0)
            return disease_name, round(probability * 100, 2)
        else:
            return "No recognizable disease detected", 0.0
            
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to connect to the Plant.id API: {str(e)}")
