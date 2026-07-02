# AI Co-worker Engine

An engine behind workplace NPCs that act with persona, memory, goals, tools, and safety, generalizable across simulations.

## Quickstart

1. Install dependencies:
   ```bash
   uv sync
   ```
2. Set up your environment variables:
   ```bash
   cp .env.example .env
   # Add your OPENAI_API_KEY to .env
   ```
3. Run the application:
   ```bash
   uv run python main.py
   ```

## Project Structure

- `main.py`: Entrypoint for the application.
- `app/`: Contains the core application logic (orchestration, personas, memory, rag, tools, safety, llm, api).
- `config/`: Configuration and settings.
- `knowledge/`: Knowledge base files for RAG.
- `ui/`: Gradio frontend.
- `tests/`: Tests.
- `docs/`: Design documents.
- `deck/`: Presentation deck.
