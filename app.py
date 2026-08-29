"""Personalized workout plan generator powered by Groq and Streamlit."""

import os

import streamlit as st
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

def _api_key() -> str | None:
    """Read the key from Streamlit secrets first, then the environment."""
    try:
        secret_key = st.secrets.get("GROQ_API_KEY")
    except (FileNotFoundError, KeyError):
        secret_key = None
    return secret_key or os.getenv("GROQ_API_KEY")

def generate_workout_plan(
    goal: str,
    experience: str,
    days_per_week: int,
    equipment: str,
    limitations: str = "",
) -> str:
    """Generate a practical, structured weekly plan from the user's constraints."""
    valid_goals = {"Build muscle", "Lose fat", "General fitness", "Improve endurance"}
    valid_experience = {"Beginner", "Intermediate", "Advanced"}
    valid_equipment = {"No equipment", "Home dumbbells", "Full gym"}

    if goal not in valid_goals:
        raise ValueError("Please choose a valid fitness goal.")
    if experience not in valid_experience:
        raise ValueError("Please choose a valid experience level.")
    if not 1 <= days_per_week <= 7:
        raise ValueError("Choose between 1 and 7 training days per week.")
    if equipment not in valid_equipment:
        raise ValueError("Please choose a valid equipment option.")

    limitation_note = limitations.strip() or "None provided"
    injury_instruction = (
        "Include this exact note near the top: 'Because you mentioned a limitation, "
        "check with a qualified professional before training and stop if it causes pain.' "
        "Offer lower-impact alternatives and do not diagnose or make medical claims."
        if limitations.strip()
        else "Do not add medical advice or an injury disclaimer because no limitations were provided."
    )
    prompt = f"""You are a thoughtful personal trainer writing a plan a real person can follow.

Client profile:
- Fitness goal: {goal}
- Experience level: {experience}
- Training days available: {days_per_week} per week
- Equipment access: {equipment}
- Injuries or limitations: {limitation_note}

Create a realistic {days_per_week}-day weekly workout plan. Respect every constraint above:
never prescribe equipment the client does not have, never ignore a limitation, and scale
volume and exercise complexity to the experience level. Use the remaining days for rest,
walking, mobility, or full rest as appropriate.

Return Markdown with exactly these sections:
1. A brief 'Plan overview' with the weekly structure and progression approach.
2. One heading for each training day (Day 1, Day 2, etc.). For each day include a short
   focus, warm-up, and a table with Exercise | Sets | Reps or time | Rest | Coaching cue.
3. 'Recovery and progression' with simple guidance for the next 4 weeks.
4. 'Safety note' with a concise reminder to use controlled form and stop for sharp pain.

Keep sessions to roughly 30-60 minutes, provide substitutions when useful, and do not
invent medical diagnoses, promises, or body-shaming language.
{injury_instruction}"""

    api_key = _api_key()
    if not api_key:
        raise RuntimeError(
            "No Groq API key found. Add GROQ_API_KEY to your environment or Streamlit secrets."
        )

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=os.getenv("GROQ_MODEL"),
            messages=[
                {
                    "role": "system",
                    "content": "You produce clear, safe, constraint-aware workout plans.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.5,
            max_tokens=2000,
        )
        response = completion.choices[0].message.content
        print (response.strip())
        if not isinstance(response, str) or not response.strip():
            raise ValueError("The model returned an empty plan.")
        return response.strip()
    except Exception as error:
        raise RuntimeError(
            "The plan could not be generated. Check your API key, network connection, "
            "and Groq rate limits, then try again."
        ) from error





def main() -> None:
    st.set_page_config(page_title="Form / Workout Planner", page_icon=":muscle:", layout="wide")

    st.title("Workout Plan Generator")

    with st.form("workout_inputs"):
        st.subheader("Provide your inputs for a personalized plan")
        first_row = st.columns(2)
        with first_row[0]:
            goal = st.selectbox("Fitness goal", ["Build muscle", "Lose fat", "General fitness", "Improve endurance"])
        with first_row[1]:
            experience = st.selectbox("Experience level", ["Beginner", "Intermediate", "Advanced"])
        second_row = st.columns([1, 1, 1])
        with second_row[0]:
            days = st.slider("Days available per week", min_value=1, max_value=7, value=3)
        with second_row[1]:
            equipment = st.selectbox("Equipment access", ["No equipment", "Home dumbbells", "Full gym"])
        with second_row[2]:
            st.metric("Weekly commitment", f"{days} day{'s' if days != 1 else ''}")
        limitations = st.text_area(
            "Injuries or limitations (optional)",
            placeholder="Example: sensitive knees, no overhead pressing",
            height=90,
        )
        submitted = st.form_submit_button("Generate plan", use_container_width=True)

    if submitted:
        with st.spinner("Building your week..."):
            try:
                plan = generate_workout_plan(goal, experience, days, equipment, limitations)
            except (ValueError, RuntimeError) as error:
                st.error(str(error))
            else:
                st.session_state["plan"] = plan

    if "plan" in st.session_state:
        st.divider()
        st.subheader("Your weekly plan")
        st.markdown(f"<div class='plan-shell'>{st.session_state['plan']}</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    print (__name__)
    main()