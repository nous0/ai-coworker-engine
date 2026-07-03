from pydantic import BaseModel, Field
from typing import List, Optional

class StudyTodo(BaseModel):
    id: str
    title: str
    description: str = ""
    is_completed: bool = False

class StudySection(BaseModel):
    title: str
    todos: List[StudyTodo]

class StudyPlan(BaseModel):
    title: str
    sections: List[StudySection]

def mark_todo_completed(plan: StudyPlan, todo_id: str):
    for section in plan.sections:
        for todo in section.todos:
            if todo.id == todo_id:
                todo.is_completed = True
                return

def get_plan_progress(plan: StudyPlan) -> str:
    total = sum(len(s.todos) for s in plan.sections)
    if total == 0:
        return "No tasks in plan."
        
    completed = sum(1 for s in plan.sections for t in s.todos if t.is_completed)
    pct = int((completed / total) * 100)
    
    md = f"**Tiến độ học tập: {completed}/{total} ({pct}%)**\n\n"
    
    for s in plan.sections:
        md += f"### {s.title}\n"
        for t in s.todos:
            if t.is_completed:
                md += f"☑️ ~~{t.title}~~ <br>\n"
            else:
                md += f"⬜ {t.title} <br>\n"
                
    return md
