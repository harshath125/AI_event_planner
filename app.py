from flask import Flask, render_template, request, jsonify, session
from utils.ai_helper import AIHelper
import json
import uuid
from datetime import datetime

app = Flask(__name__)
app.config.from_object('config.Config')

# In-memory storage (use database in production)
events_db = {}
ai_helper = AIHelper()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    user_events = list(events_db.values())
    return render_template('dashboard.html', events=user_events)

@app.route('/create-event')
def create_event():
    return render_template('create_event.html')

@app.route('/api/generate-event', methods=['POST'])
def generate_event():
    data = request.json
    
    event_id = str(uuid.uuid4())
    event_data = {
        'id': event_id,
        'name': data['event_name'],
        'type': data['event_type'],
        'attendees': int(data['attendees']),
        'duration': int(data['duration']),
        'budget': data.get('budget'),
        'num_members': int(data['num_members']),
        'created_at': datetime.now().isoformat()
    }
    
    # Generate tasks using AI
    tasks_response = ai_helper.generate_tasks(
        event_data['type'], 
        event_data['attendees'], 
        event_data['duration']
    )
    event_data['tasks'] = tasks_response.get('tasks', [])
    
    # Allocate tasks to specified number of members
    allocation_response = ai_helper.allocate_tasks_to_members(
        event_data['tasks'],
        event_data['num_members']
    )
    event_data['allocations'] = allocation_response.get('allocations', [])
    
    # Estimate budget in INR
    budget_response = ai_helper.estimate_budget_inr(
        event_data['type'],
        event_data['attendees'],
        event_data['duration'],
        event_data['budget']
    )
    event_data['budget_breakdown'] = budget_response.get('budget_breakdown', {})
    event_data['estimated_total'] = budget_response.get('total', 0)
    event_data['currency'] = budget_response.get('currency', 'INR')
    
    # Store event
    events_db[event_id] = event_data
    
    return jsonify({'success': True, 'event_id': event_id})

@app.route('/event/<event_id>')
def event_details(event_id):
    event = events_db.get(event_id)
    if not event:
        return "Event not found", 404
    return render_template('event_details.html', event=event)

@app.route('/api/ask-question', methods=['POST'])
def ask_question():
    data = request.json
    event_id = data['event_id']
    question = data['question']
    
    event = events_db.get(event_id)
    if not event:
        return jsonify({'error': 'Event not found'}), 404
    
    answer = ai_helper.answer_question(question, event)
    return jsonify({'answer': answer})

@app.route('/api/reassign-task', methods=['POST'])
def reassign_task():
    data = request.json
    event_id = data['event_id']
    task_name = data['task_name']
    new_member = data['new_member']
    
    event = events_db.get(event_id)
    if not event:
        return jsonify({'error': 'Event not found'}), 404
    
    # Update task allocation
    for allocation in event['allocations']:
        if task_name in allocation['tasks']:
            allocation['tasks'].remove(task_name)
            break
    
    # Add to new member
    for allocation in event['allocations']:
        if allocation['member'] == new_member:
            allocation['tasks'].append(task_name)
            break
    else:
        # Create new allocation if member doesn't exist
        event['allocations'].append({
            'member': new_member,
            'tasks': [task_name],
            'total_hours': 0
        })
    
    return jsonify({'success': True})

if __name__ == '__main__':
    app.run(debug=True)