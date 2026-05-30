import os
from flask import Flask, render_template, request, jsonify, session
import random

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-prod')

# ---------- HARDCODED CATALOG (slop tier) ----------
RECIPES = [
    {
        "id": 1,
        "title": "Tomato Basil Pasta",
        "blurb": "Simple pasta with fresh tomatoes, basil, garlic, and olive oil.",
        "tags": ["tomato", "basil", "pasta", "garlic", "olive oil", "vegetarian"],
        "prep_time": 20,
        "diet": "vegetarian",
        "ingredients": ["pasta", "tomato", "basil", "garlic", "olive oil", "salt", "pepper"]
    },
    {
        "id": 2,
        "title": "Chicken Stir Fry",
        "blurb": "Quick chicken and veggie stir fry with soy sauce and ginger.",
        "tags": ["chicken", "broccoli", "carrot", "soy sauce", "ginger", "garlic"],
        "prep_time": 25,
        "diet": "none",
        "ingredients": ["chicken breast", "broccoli", "carrot", "soy sauce", "ginger", "garlic", "oil"]
    },
    {
        "id": 3,
        "title": "Black Bean Tacos",
        "blurb": "Hearty black bean tacos with avocado, lime, and cilantro.",
        "tags": ["black bean", "taco", "avocado", "lime", "cilantro", "vegetarian"],
        "prep_time": 15,
        "diet": "vegetarian",
        "ingredients": ["black beans", "tortilla", "avocado", "lime", "cilantro", "onion", "cumin"]
    },
    {
        "id": 4,
        "title": "Omelette",
        "blurb": "Fluffy eggs with cheese, mushrooms, and spinach.",
        "tags": ["egg", "cheese", "mushroom", "spinach", "breakfast"],
        "prep_time": 10,
        "diet": "vegetarian",
        "ingredients": ["eggs", "cheese", "mushrooms", "spinach", "butter", "salt", "pepper"]
    },
    {
        "id": 5,
        "title": "Peanut Butter Banana Smoothie",
        "blurb": "Creamy smoothie with peanut butter, banana, and milk.",
        "tags": ["peanut butter", "banana", "milk", "smoothie", "breakfast"],
        "prep_time": 5,
        "diet": "vegetarian",
        "ingredients": ["peanut butter", "banana", "milk", "honey", "ice"]
    },
    {
        "id": 6,
        "title": "Grilled Cheese Sandwich",
        "blurb": "Crispy buttery bread with melted cheddar.",
        "tags": ["bread", "cheese", "butter", "sandwich"],
        "prep_time": 10,
        "diet": "vegetarian",
        "ingredients": ["bread", "cheddar cheese", "butter"]
    },
    {
        "id": 7,
        "title": "Lentil Soup",
        "blurb": "Warming lentil soup with carrots, celery, and cumin.",
        "tags": ["lentil", "carrot", "celery", "cumin", "soup", "vegetarian"],
        "prep_time": 35,
        "diet": "vegan",
        "ingredients": ["lentils", "carrot", "celery", "onion", "garlic", "cumin", "vegetable broth"]
    },
    {
        "id": 8,
        "title": "Spaghetti Carbonara",
        "blurb": "Classic carbonara with egg, parmesan, and pancetta.",
        "tags": ["pasta", "egg", "parmesan", "pancetta", "italian"],
        "prep_time": 20,
        "diet": "none",
        "ingredients": ["spaghetti", "eggs", "parmesan", "pancetta", "black pepper", "salt"]
    },
    {
        "id": 9,
        "title": "Fruit Salad",
        "blurb": "Fresh mix of seasonal fruits with honey-lime dressing.",
        "tags": ["fruit", "honey", "lime", "salad", "vegan"],
        "prep_time": 10,
        "diet": "vegan",
        "ingredients": ["strawberries", "blueberries", "mango", "lime", "honey", "mint"]
    },
    {
        "id": 10,
        "title": "Microwave Mug Pizza",
        "blurb": "Emergency pizza in a mug — dough, sauce, cheese, done.",
        "tags": ["pizza", "microwave", "cheese", "quick"],
        "prep_time": 5,
        "diet": "vegetarian",
        "ingredients": ["flour", "baking powder", "milk", "tomato sauce", "mozzarella", "oregano"]
    }
]

# In-memory feedback store (per session simplicity)
feedback_store = {}  # {session_id: {recipe_id: 1 (thumbs up) or -1 (thumbs down)}}

def get_session_id():
    if 'session_id' not in session:
        session['session_id'] = str(random.randint(100000, 999999))
    return session['session_id']

def recommend(user_tags, user_diet, max_time):
    """Simple keyword overlap scoring."""
    scored = []
    for recipe in RECIPES:
        score = 0
        # Tag overlap
        for tag in user_tags:
            if tag.lower() in [t.lower() for t in recipe['tags']]:
                score += 1
        # Diet bonus
        if user_diet and user_diet != 'none':
            if recipe['diet'] == user_diet:
                score += 2
        # Prep time penalty
        if max_time and recipe['prep_time'] > max_time:
            score -= 1
        # Feedback influence
        sid = get_session_id()
        if sid in feedback_store:
            fb = feedback_store[sid].get(recipe['id'], 0)
            score += fb * 2  # thumbs up adds 2, thumbs down subtracts 2
        scored.append((score, recipe))
    # Sort descending by score
    scored.sort(key=lambda x: -x[0])
    # Return top 10
    return [r for _, r in scored[:10]]

@app.route('/', methods=['GET', 'POST'])
def index():
    all_tags = sorted(list(set(tag for r in RECIPES for tag in r['tags'])))
    results = []
    selected_tags = []
    selected_diet = 'none'
    max_time = 60
    if request.method == 'POST':
        selected_tags = request.form.getlist('tags')
        selected_diet = request.form.get('diet', 'none')
        max_time_str = request.form.get('max_time', '60')
        try:
            max_time = int(max_time_str)
        except:
            max_time = 60
        results = recommend(selected_tags, selected_diet, max_time)
    return render_template('index.html',
                           recipes=results,
                           all_tags=all_tags,
                           selected_tags=selected_tags,
                           selected_diet=selected_diet,
                           max_time=max_time)

@app.route('/feedback', methods=['POST'])
def feedback():
    data = request.get_json()
    recipe_id = data.get('recipe_id')
    thumbs = data.get('thumbs')  # 'up' or 'down'
    sid = get_session_id()
    if sid not in feedback_store:
        feedback_store[sid] = {}
    if thumbs == 'up':
        feedback_store[sid][recipe_id] = 1
    elif thumbs == 'down':
        feedback_store[sid][recipe_id] = -1
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True)
# idk
