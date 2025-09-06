from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime
import json
import os
import logging

logging.basicConfig(level=logging.DEBUG)

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})
DB_FILE = "mood_data.json"


@app.route('/')
def index():
    return jsonify({'status': 'server is running'})


def load_data():
    try:
        if os.path.exists(DB_FILE):
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"moods": []}
    except Exception as e:
        app.logger.error(f"Load error: {e}")
        return {"moods": []}


def save_data(data):
    try:
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        app.logger.error(f"Save error: {e}")


@app.route('/moods', methods=['GET'])
def get_moods():
    data = load_data()
    return jsonify(data['moods'])


@app.route('/moods', methods=['POST'])
def add_moods():
    data = load_data()
    new_mood = request.json
    new_mood['id'] = len(data['moods']) + 1
    new_mood['timestamp'] = datetime.now().isoformat()

    if 'rating' not in new_mood:
        new_mood['rating'] = None
    if 'reason' not in new_mood:
        new_mood['reason'] = None

    data['moods'].append(new_mood)
    save_data(data)
    return jsonify({'status': 'success', 'id': new_mood['id']}), 201


@app.route('/moods/<int:mood_id>/reason', methods=['POST'])
def add_reason(mood_id):
    data = load_data()

    for mood in data['moods']:
        if mood['id'] == mood_id:
            reason_data = request.json
            mood['reason'] = reason_data.get('reason')
            save_data(data)
            return jsonify({'status': 'success', 'mood_id': mood_id})

    return jsonify({'status': 'error', 'message': 'Mood not found'}), 404


@app.route('/users/<user_id>/stats', methods=['GET'])
def get_user_stats(user_id):
    data = load_data()
    user_moods = [mood for mood in data['moods'] if mood.get('user_id') == user_id]

    mood_counts = {'Хорошо': 0, 'Нормально': 0, 'Плохо': 0}
    ratings = []
    reasons_count = 0

    for mood in user_moods:
        mood_text = mood.get('mood', '')
        if mood_text in mood_counts:
            mood_counts[mood_text] += 1

        rating = mood.get('rating')
        if rating is not None:
            ratings.append(rating)

        if mood.get('reason'):
            reasons_count += 1

    average_rating = round(sum(ratings) / len(ratings), 1) if ratings else 0

    return jsonify({
        'user_id': user_id,
        'total': len(user_moods),
        'good': mood_counts['Хорошо'],
        'neutral': mood_counts['Нормально'],
        'bad': mood_counts['Плохо'],
        'average_rating': average_rating,
        'total_ratings': len(ratings),
        'reasons_count': reasons_count
    })


@app.route('/users/<user_id>/reasons', methods=['GET'])
def get_user_reasons(user_id):
    data = load_data()
    user_moods = [mood for mood in data['moods']
                  if mood.get('user_id') == user_id and mood.get('reason')]

    reasons = []
    for mood in user_moods:
        reasons.append({
            'id': mood['id'],
            'mood': mood['mood'],
            'reason': mood['reason'],
            'timestamp': mood['timestamp'],
            'rating': mood.get('rating')
        })

    return jsonify({
        'user_id': user_id,
        'total_reasons': len(reasons),
        'reasons': reasons
    })


if __name__ == '__main__':
    print("Сервер запущен: http://0.0.0.0:8000")
    app.run(host='0.0.0.0', port=8000, debug=True)