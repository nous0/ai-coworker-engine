import sqlite3
import json
import os
from app.orchestration.state import SimulationState
from app.models.gucci_plan import GUCCI_DEFAULT_PLAN
from app.models.study_plan import StudyPlan

class MemoryStore:
    def __init__(self, db_path: str = "database/memory.sqlite3"):
        self.db_path = db_path
        self._init_db()
        
    def _init_db(self):

        if not os.path.exists("database"):
            os.makedirs("database")
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    state_json TEXT
                )
            ''')
            
    def get_session(self, session_id: str) -> SimulationState:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT state_json FROM sessions WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            if row:
                try:
                    return SimulationState.model_validate_json(row[0])
                except Exception:
                    pass
            
            state = SimulationState(session_id=session_id)
            state.current_study_plan = StudyPlan(**GUCCI_DEFAULT_PLAN)
            return state
            
    def save_session(self, state: SimulationState):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sessions (session_id, state_json) VALUES (?, ?)",
                (state.session_id, state.model_dump_json())
            )
