# Workout Plan Generator

A single-page Streamlit app that turns a user's goal, experience, schedule, equipment, and
limitations into a structured weekly workout plan using the Groq API.

## Run locally

1. Install `uv`, then create the environment and install dependencies from `pyproject.toml`:

	```bash
	uv sync
	```

2. Set `GROQ_API_KEY` in your environment, or create `.streamlit/secrets.toml`:

	```toml
	GROQ_API_KEY = "your_groq_api_key_here"
	```

3. Start the app:

	```bash
	uv run streamlit run app.py
	```
