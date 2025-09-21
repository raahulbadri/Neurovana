import json
import os
import random
import time
from datetime import datetime, timedelta

import google.generativeai as genai
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

# --- AI Configuration ---
# It's recommended to set the API key as an environment variable for security
try:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY environment variable not set.")
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel('gemini-pro')
except Exception as e:
    print(f"Error configuring Gemini AI: {e}")
    model = None

# --- In-Memory Data Store (for Hackathon Prototype) ---
# Simulating a real-time data source and user settings
vitals_data = {
    "heart_rate": 70,
    "sp_o2": 98,
    "anxiety_score_history": [20, 22, 25],
    "last_update": datetime.now(),
    "panic_mode_until": datetime.now()
}

ai_persona = {
    "name": "Aura",
    "gender": "female",
    "style": "a friendly and empathetic assistant",
    "traits": "calm, insightful, and supportive"
}

chat_history_store = []

# --- Helper Functions ---
def get_system_prompt():
    """Generates the system prompt based on the current AI persona."""
    return (
        f"You are {ai_persona['name']}, a {ai_persona['gender']} AI companion. "
        f"Your communication style is {ai_persona['style']}. "
        f"You are known for being {ai_persona['traits']}. "
        "Your goal is to help the user feel calm and understood. "
        "Keep your responses concise and helpful."
    )

def generate_new_anxiety_score():
    """Simulates fluctuations in the user's anxiety score."""
    global vitals_data
    last_score = vitals_data["anxiety_score_history"][-1]
    
    # Check if we are in "panic mode"
    if datetime.now() < vitals_data["panic_mode_until"]:
        # Spike the score and keep it high
        new_score = random.randint(80, 95)
        vitals_data["heart_rate"] = random.randint(110, 130)
        vitals_data["sp_o2"] = random.randint(95, 97)
    else:
        # Normal fluctuation
        change = random.randint(-3, 4)
        new_score = max(10, min(90, last_score + change))
        # Correlate vitals to score
        vitals_data["heart_rate"] = 60 + int(new_score * 0.5)
        vitals_data["sp_o2"] = max(95, 99 - int(new_score / 20))

    vitals_data["anxiety_score_history"].append(new_score)
    if len(vitals_data["anxiety_score_history"]) > 20: # Keep history trimmed
        vitals_data["anxiety_score_history"].pop(0)

# --- API Views ---

@csrf_exempt
def get_vitals(request):
    """
    API endpoint to get the latest simulated vitals and anxiety score.
    A POST request triggers a panic attack simulation.
    A DELETE request stops the simulation.
    """
    global vitals_data
    if request.method == 'POST': # Used for "Simulate Panic Attack"
        vitals_data["panic_mode_until"] = datetime.now() + timedelta(seconds=20)
        return JsonResponse({"status": "Panic simulation started."})
    
    if request.method == 'DELETE': # Used to stop the simulation
        vitals_data["panic_mode_until"] = datetime.now()
        return JsonResponse({"status": "Panic simulation stopped."})
        
    generate_new_anxiety_score()
    return JsonResponse({
        "heartRate": vitals_data["heart_rate"],
        "spO2": vitals_data["sp_o2"],
        "anxietyScoreHistory": vitals_data["anxiety_score_history"]
    })

@csrf_exempt
def get_recommendations(request):
    """
    API endpoint to get AI-generated recommendations for a specific category.
    """
    if request.method == 'POST':
        if not model:
            return JsonResponse({"error": "AI Model not configured"}, status=500)
            
        try:
            data = json.loads(request.body)
            category = data.get('category')
            if not category:
                return JsonResponse({"error": "Category not provided"}, status=400)

            prompt = f"Provide a few recommendations for calming {category.lower()} for someone feeling anxious. Format the response as a simple, unstyled HTML list (<ul> and <li> tags). For example: <ul><li>Recommendation 1</li><li>Recommendation 2</li></ul>. Make them specific and soothing."
            
            response = model.generate_content(prompt)
            return JsonResponse({"recommendations": response.text})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def chat_with_ai(request):
    """
    API endpoint for the chat functionality. Manages conversation history.
    """
    global chat_history_store
    if request.method == 'POST':
        if not model:
            return JsonResponse({"error": "AI Model not configured"}, status=500)
            
        try:
            data = json.loads(request.body)
            user_message = data.get('message')
            if not user_message:
                return JsonResponse({"error": "Message not provided"}, status=400)

            # Construct the conversation with persona and history
            full_prompt = get_system_prompt() + "\n\n"
            for entry in chat_history_store:
                full_prompt += f"{entry['role']}: {entry['text']}\n"
            full_prompt += f"user: {user_message}"

            response = model.generate_content(full_prompt)

            # Update history
            chat_history_store.append({"role": "user", "text": user_message})
            chat_history_store.append({"role": "assistant", "text": response.text})

            # Keep history from getting too long for the prototype
            if len(chat_history_store) > 10:
                chat_history_store = chat_history_store[-10:]

            return JsonResponse({"reply": response.text})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Invalid request method"}, status=405)

@csrf_exempt
def update_persona(request):
    """
    API endpoint to update the AI's persona and reset the chat.
    """
    global ai_persona, chat_history_store
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            ai_persona['name'] = data.get('name', ai_persona['name'])
            ai_persona['gender'] = data.get('gender', ai_persona['gender'])
            ai_persona['style'] = data.get('style', ai_persona['style'])
            ai_persona['traits'] = data.get('traits', ai_persona['traits'])

            # Reset chat history since the persona has changed
            chat_history_store = []
            
            return JsonResponse({"status": "Persona updated successfully.", "new_persona": ai_persona})
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Invalid request method"}, status=405)

