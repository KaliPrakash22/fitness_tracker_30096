import streamlit as st
import fitness_backend as db
from datetime import date
import pandas as pd
import plotly.express as px

# --- Page Setup ---
st.set_page_config(page_title="Personal Fitness Tracker", layout="wide")
st.title("🏋️‍♂️Kali_Prakash_30096")
db.create_tables()

# --- Session State Management ---
if 'user_id' not in st.session_state:
    st.session_state['user_id'] = None

# --- User Authentication and Initial Screen ---
if st.session_state['user_id'] is None:
    st.markdown("### Welcome! 👋")
    st.info("Please log in or register to access the full application.")
    
    st.header("Existing User Login")
    user_email = st.text_input("Enter your email:")
    if st.button("Log In"):
        user_profile = db.get_user_profile(user_email)
        if user_profile:
            st.session_state['user_id'] = user_profile['user_id']
            st.success(f"Welcome back, {user_profile['name']}!")
            st.experimental_rerun()  # Rerun to show dashboard
        else:
            st.error("User not found. Please register below.")
    
    st.markdown("---")
    st.header("New User Registration")
    new_name = st.text_input("Name:")
    new_email = st.text_input("Email:")
    new_weight = st.number_input("Weight (kg):", min_value=1.0)
    if st.button("Register"):
        user_id = db.create_user(new_name, new_email, new_weight)
        if user_id:
            st.success("Registration successful! You can now log in.")
        else:
            st.error("Registration failed. Email may already be in use.")

else:
    # --- Main Application (Visible after login) ---
    
    st.sidebar.header("Navigation")
    app_mode = st.sidebar.radio("Go to", ["Dashboard", "Log Workout", "Leaderboard", "Friends & Goals"])

    if app_mode == "Dashboard":
        st.header("Your Fitness Dashboard")
        user_profile = db.get_user_profile(st.session_state['user_id'])
        st.markdown(f"**Name:** {user_profile.get('name')}")
        st.markdown(f"**Email:** {user_profile.get('email')}")
        st.markdown(f"**Weight:** {user_profile.get('weight')} kg")
        
        st.subheader("Your Workout History")
        workout_history_df = db.get_workout_history(st.session_state['user_id'])
        if not workout_history_df.empty:
            st.dataframe(workout_history_df, use_container_width=True)
        else:
            st.info("You have not logged any workouts yet.")
            
    elif app_mode == "Log Workout":
        st.header("Log a New Workout")
        workout_date = st.date_input("Workout Date", date.today())
        duration = st.number_input("Duration (minutes)", min_value=1, value=30)
        
        st.subheader("Add Exercises")
        num_exercises = st.number_input("Number of exercises", min_value=1, value=1)
        exercises = []
        for i in range(int(num_exercises)):
            st.markdown(f"**Exercise #{i+1}**")
            exercise_name = st.text_input("Name", key=f"ex_name_{i}")
            sets = st.number_input("Sets", min_value=1, value=3, key=f"sets_{i}")
            reps = st.number_input("Reps", min_value=1, value=10, key=f"reps_{i}")
            weight = st.number_input("Weight (kg)", min_value=0.0, value=20.0, key=f"weight_{i}")
            exercises.append({'name': exercise_name, 'sets': sets, 'reps': reps, 'weight': weight})
            
        if st.button("Save Workout"):
            if all(ex['name'] for ex in exercises):
                success = db.log_workout(st.session_state['user_id'], workout_date, duration, exercises)
                if success:
                    st.success("Workout logged successfully!")
                else:
                    st.error("Failed to log workout. Please check your inputs.")
            else:
                st.warning("Please fill in all exercise names.")

    elif app_mode == "Leaderboard":
        st.header("Leaderboard")
        st.subheader("Ranked by Total Workouts")
        leaderboard_df = db.get_leaderboard_data()
        if not leaderboard_df.empty:
            leaderboard_df['Rank'] = leaderboard_df['total_workouts'].rank(method='dense', ascending=False).astype(int)
            st.dataframe(leaderboard_df.sort_values('Rank'), use_container_width=True)
        else:
            st.info("No workout data available for the leaderboard.")
            
    elif app_mode == "Friends & Goals":
        st.header("Add a Friend")
        friend_email = st.text_input("Enter your friend's email:")
        if st.button("Add Friend"):
            if db.add_friend(st.session_state['user_id'], friend_email):
                st.success(f"Friend request sent to {friend_email}!")
            else:
                st.error("Failed to add friend. They may not be a user.")
                
        st.header("Set a Goal")
        st.info("This feature is for future development. The backend is set up to handle it.")

    # --- Business Insights ---
    st.sidebar.markdown("---")
    st.sidebar.header("📊 Insights")
    insights = db.get_business_insights()
    if insights:
        st.sidebar.metric("Total Users", insights.get('total_users', 0))
        st.sidebar.metric("Total Workout Time (minutes)", insights.get('total_duration', 0))
        st.sidebar.metric("Avg. Workout Duration", f"{insights.get('avg_duration', 0.0):.2f} min")
        st.sidebar.metric("Min User Weight", f"{insights.get('min_weight', 0.0):.2f} kg")
        st.sidebar.metric("Max User Weight", f"{insights.get('max_weight', 0.0):.2f} kg")
    else:
        st.sidebar.warning("No insights available. Please check your data.")