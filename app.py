from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
import requests
import google.generativeai as poki
import os

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})

# Configure Gemini model
poki.configure(api_key=os.getenv("GEMINI_API_KEY", "AIzaSyD9xH034GyER34QNDV9t_r5t9SpXdtrj34"))  # Use environment variable
model = poki.GenerativeModel("models/gemini-1.5-pro-latest")

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    user_prompt = data.get('message')
    chat_id = data.get('chatId')  # Included for compatibility with your HTML

    if not user_prompt:
        return jsonify({'error': 'No message provided'}), 400

    try:
        response = model.generate_content(user_prompt)
        # Handle the response based on its structure
        reply = response.text if hasattr(response, "text") else response.candidates[0].content.parts[0].text
        return jsonify({'response': reply})  # Match the key expected by your HTML
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get-hospitals', methods=['POST'])
def get_hospitals():
    location_name = request.form['location']

    # Step 1: Get lat/lng from Nominatim API
    geocode_url = f"https://nominatim.openstreetmap.org/search?format=json&q={location_name}"
    headers = {'User-Agent': 'MediCareAI/1.0 (contact@medicareai.com)'}
    geo_response = requests.get(geocode_url, headers=headers)
    geo_data = geo_response.json()

    if not geo_data:
        return jsonify({'error': 'Location not found.'})

    lat = geo_data[0]['lat']
    lon = geo_data[0]['lon']

    # Step 2: Use Overpass API to find nearby hospitals
    overpass_url = "http://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    (
      node["amenity"="hospital"](around:5000,{lat},{lon});
      way["amenity"="hospital"](around:5000,{lat},{lon});
      relation["amenity"="hospital"](around:5000,{lat},{lon});
    );
    out center;
    """
    response = requests.post(overpass_url, data={'data': query})
    data = response.json()

    hospitals = []
    for element in data['elements']:
        name = element['tags'].get('name', 'Unnamed Hospital')
        lat = element.get('lat') or element.get('center', {}).get('lat')
        lon = element.get('lon') or element.get('center', {}).get('lon')
        phone = element['tags'].get('phone', 'Phone not available')

        hospitals.append({
            'name': name,
            'latitude': float(lat),
            'longitude': float(lon),
            'phone': phone
        })

    return jsonify({'hospitals': hospitals})

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5001, debug=True)