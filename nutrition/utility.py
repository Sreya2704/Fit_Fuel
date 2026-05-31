from dotenv import load_dotenv
import os
load_dotenv()

GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')

from google import genai
from google.genai import types

def analyze_food(image):
  
    food_image = image
    if not food_image:
        return {"error": "No image provided"}

    # 2. Initialize the New Client
    # Replace with your actual API key or use an environment variable
    client = genai.Client(api_key=GOOGLE_API_KEY)

    # 3. Read image bytes
    image_bytes = food_image.read()

    # 4. Define the Prompt & Schema
    prompt = "You are a nutrition expert. Identify the food in the image and estimate calories.get me response.txt with calorie_low, calorie_high, food name , based on the current indian standard time respond any of these  meal_type also (breakfast,lunch,snack,dinner) as json."

    try:
        # Using the new SDK's generate_content
        response = client.models.generate_content(
            model="gemini-2.5-flash", # or gemini-1.5-flash
            contents=[
                prompt,
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=food_image.content_type
                )
            ],
            config=types.GenerateContentConfig(
                system_instruction="You are a clinical nutritionist. Return ONLY JSON.",
                response_mime_type="application/json",
                # Explicit schema ensures the JSON structure is 100% consistent
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "food_name": {"type": "STRING"},
                        "average_calorie": {"type": "NUMBER"},
                        "meal_type":{"type":"STRING"}
                        # "calorie_high": {"type": "NUMBER"} # Changed to NUMBER for easier math later
                    },
                    "required": ["food_name", "average_calorie","meal_type"]
                }
            )
        )

        # 5. Access the parsed JSON directly
        # The new SDK automatically parses JSON if response_mime_type is set
     
        return response.parsed

    except Exception as e:
        return {"error": str(e)}
    


def generate_kerala_diet_plan(goal="weight loss",age =None,weight=None,gender="male",target_weight=None,duration=None):
    
    # Initialize the new Client
    client = genai.Client(api_key=GOOGLE_API_KEY)
    
    # Extract user
   
    
    prompt = f"Create a Kerala-style {goal} diet plan.User: {gender}, {age}yrs, {weight}kg. Target: {target_weight}kg in {duration} months"

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction="You are a Kerala Nutritionist. Return ONLY JSON.",
                response_mime_type="application/json",
                # This schema ensures your frontend never breaks
                response_schema={
                    "type": "OBJECT",
                    "properties": {
                        "daily_calories": {"type": "NUMBER"},
                        "diet_plan": {
                            "type": "ARRAY",
                            "items": {
                                "type": "OBJECT",
                                "properties": {
                                    "day": {"type": "STRING"},
                                    "meals": {"type": "ARRAY", "items": {"type": "STRING"}}
                                }
                            }
                        }
                    }
                }
            )
        )
        return response.parsed
    except Exception as e:
        return e



