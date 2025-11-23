import google.generativeai as genai
import json
import re
import random
from config import Config

class AIHelper:
    def __init__(self):
        genai.configure(api_key=Config.GEMINI_API_KEY)
        self.model = genai.GenerativeModel('gemini-1.5-flash')  # Updated model name
    
    def generate_tasks(self, event_type, event_size, duration):
        prompt = f"""
        Generate a comprehensive task list for a {event_type} event with {event_size} attendees lasting {duration} days.
        
        Return the response as a JSON object with the following structure:
        {{
            "tasks": [
                {{
                    "name": "Task name",
                    "description": "Task description",
                    "priority": "High/Medium/Low",
                    "estimated_hours": number,
                    "category": "Planning/Marketing/Technical/Logistics/Finance"
                }}
            ]
        }}
        
        Include tasks for planning, marketing, technical setup, logistics, and finance.
        Make sure to include at least 15-20 tasks for proper distribution.
        """
        
        try:
            response = self.model.generate_content(prompt)
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', response.text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"tasks": []}
        except Exception as e:
            print(f"Error generating tasks: {e}")
            # Fallback tasks
            return self.get_fallback_tasks(event_type)
    
    def get_fallback_tasks(self, event_type):
        """Fallback tasks if AI fails"""
        base_tasks = [
            {"name": "Venue Booking", "description": "Book and confirm venue", "priority": "High", "estimated_hours": 4, "category": "Planning"},
            {"name": "Budget Planning", "description": "Create detailed budget breakdown", "priority": "High", "estimated_hours": 3, "category": "Finance"},
            {"name": "Marketing Strategy", "description": "Develop marketing and promotion plan", "priority": "Medium", "estimated_hours": 5, "category": "Marketing"},
            {"name": "Registration Setup", "description": "Set up registration system", "priority": "High", "estimated_hours": 6, "category": "Technical"},
            {"name": "Catering Arrangement", "description": "Arrange food and refreshments", "priority": "Medium", "estimated_hours": 4, "category": "Logistics"},
            {"name": "Equipment Setup", "description": "Arrange AV and technical equipment", "priority": "High", "estimated_hours": 5, "category": "Technical"},
            {"name": "Volunteer Coordination", "description": "Recruit and manage volunteers", "priority": "Medium", "estimated_hours": 6, "category": "Planning"},
            {"name": "Social Media Promotion", "description": "Handle social media marketing", "priority": "Medium", "estimated_hours": 8, "category": "Marketing"},
            {"name": "Sponsor Outreach", "description": "Contact and manage sponsors", "priority": "Medium", "estimated_hours": 10, "category": "Finance"},
            {"name": "Event Day Coordination", "description": "Manage event day activities", "priority": "High", "estimated_hours": 12, "category": "Logistics"}
        ]
        
        if event_type == "hackathon":
            base_tasks.extend([
                {"name": "Judge Coordination", "description": "Recruit and coordinate judges", "priority": "High", "estimated_hours": 4, "category": "Planning"},
                {"name": "Prize Management", "description": "Arrange prizes and awards", "priority": "Medium", "estimated_hours": 3, "category": "Finance"},
                {"name": "Technical Infrastructure", "description": "Set up coding environment", "priority": "High", "estimated_hours": 8, "category": "Technical"}
            ])
        
        return {"tasks": base_tasks}
    
    def allocate_tasks_to_members(self, tasks, num_members):
        """Allocate tasks randomly among specified number of members"""
        # Generate member names
        member_names = [f"Member {i+1}" for i in range(num_members)]
        
        # Shuffle tasks for random allocation
        task_list = tasks.copy()
        random.shuffle(task_list)
        
        allocations = []
        for i, member in enumerate(member_names):
            # Distribute tasks evenly
            member_tasks = []
            total_hours = 0
            
            # Calculate tasks per member
            tasks_per_member = len(task_list) // num_members
            extra_tasks = len(task_list) % num_members
            
            start_idx = i * tasks_per_member
            end_idx = start_idx + tasks_per_member
            
            # Add extra task to first few members
            if i < extra_tasks:
                end_idx += 1
                start_idx += i
            else:
                start_idx += extra_tasks
                end_idx += extra_tasks
            
            # Assign tasks to this member
            for j in range(start_idx, min(end_idx, len(task_list))):
                if j < len(task_list):
                    task = task_list[j]
                    member_tasks.append(task['name'])
                    total_hours += task.get('estimated_hours', 0)
            
            allocations.append({
                "member": member,
                "tasks": member_tasks,
                "total_hours": total_hours,
                "reasoning": f"Randomly allocated {len(member_tasks)} tasks"
            })
        
        return {"allocations": allocations}
    
    def estimate_budget_inr(self, event_type, attendees, duration, total_budget=None):
        """Estimate budget in Indian Rupees"""
        if total_budget:
            # Split provided budget
            total_budget = float(total_budget)
            breakdown = {
                "venue": round(total_budget * 0.30),
                "refreshments": round(total_budget * 0.25),
                "prizes": round(total_budget * 0.20),
                "marketing": round(total_budget * 0.15),
                "miscellaneous": round(total_budget * 0.10)
            }
        else:
            # Estimate budget based on event details
            base_cost_per_person = self.get_base_cost_per_person(event_type)
            estimated_total = base_cost_per_person * attendees * duration
            
            breakdown = {
                "venue": round(estimated_total * 0.30),
                "refreshments": round(estimated_total * 0.25),
                "prizes": round(estimated_total * 0.20),
                "marketing": round(estimated_total * 0.15),
                "miscellaneous": round(estimated_total * 0.10)
            }
            total_budget = estimated_total
        
        return {
            "budget_breakdown": breakdown,
            "total": int(total_budget),
            "currency": "INR"
        }
    
    def get_base_cost_per_person(self, event_type):
        """Get base cost per person in INR based on event type"""
        costs = {
            "hackathon": 800,
            "workshop": 500,
            "seminar": 300,
            "cultural_fest": 600,
            "tech_talk": 200,
            "competition": 400
        }
        return costs.get(event_type, 400)
    
    def answer_question(self, question, event_data):
        prompt = f"""
        Answer this question about the event planning:
        Question: {question}
        Event Data: {json.dumps(event_data, indent=2)}
        
        Provide a helpful and specific answer based on the event data.
        Keep the response concise and relevant.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error answering question: {e}")
            return "Sorry, I couldn't process your question at the moment."