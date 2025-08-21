# backend.py

import psycopg2
import pandas as pd
from typing import List, Dict, Any
from datetime import date

# Replace with your PostgreSQL credentials
DB_HOST = "localhost"
DB_NAME = "Fitness"
DB_USER = "postgres"
DB_PASSWORD = "KaliNew"

def get_db_connection():
    """Establishes and returns a connection to the PostgreSQL database."""
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except psycopg2.OperationalError as e:
        print(f"Error connecting to database: {e}")
        return None

def create_tables():
    """Creates all necessary tables for the application."""
    conn = get_db_connection()
    if not conn:
        return
    
    cur = conn.cursor()
    try:
        # User table
        cur.execute("""CREATE TABLE IF NOT EXISTS users (user_id SERIAL PRIMARY KEY, name VARCHAR(255) NOT NULL, email VARCHAR(255) UNIQUE NOT NULL, weight DECIMAL(5, 2));""")
        # Workouts table
        cur.execute("""CREATE TABLE IF NOT EXISTS workouts (workout_id SERIAL PRIMARY KEY, user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE, workout_date DATE NOT NULL, duration_minutes INTEGER NOT NULL);""")
        # Exercises table
        cur.execute("""CREATE TABLE IF NOT EXISTS exercises (exercise_id SERIAL PRIMARY KEY, workout_id INTEGER REFERENCES workouts(workout_id) ON DELETE CASCADE, exercise_name VARCHAR(255) NOT NULL, sets INTEGER, reps INTEGER, weight_lifted_kg DECIMAL(10, 2));""")
        # Goals table
        cur.execute("""CREATE TABLE IF NOT EXISTS goals (goal_id SERIAL PRIMARY KEY, user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE, goal_name VARCHAR(255) NOT NULL, target_value DECIMAL(10, 2) NOT NULL, is_complete BOOLEAN DEFAULT FALSE);""")
        # Friends table
        cur.execute("""CREATE TABLE IF NOT EXISTS friends (user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE, friend_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE, PRIMARY KEY (user_id, friend_id), CONSTRAINT chk_different_users CHECK (user_id != friend_id));""")
        conn.commit()
    except (Exception, psycopg2.Error) as error:
        conn.rollback()
        print(f"Error creating tables: {error}")
    finally:
        if conn:
            cur.close()
            conn.close()

# --- CRUD Operations ---

# CREATE
def create_user(name: str, email: str, weight: float) -> int:
    """Creates a new user and returns their user_id."""
    conn = get_db_connection()
    if not conn: return None
    cur = conn.cursor()
    try:
        cur.execute("INSERT INTO users (name, email, weight) VALUES (%s, %s, %s) RETURNING user_id;", (name, email, weight))
        user_id = cur.fetchone()[0]
        conn.commit()
        return user_id
    except (Exception, psycopg2.Error) as error:
        conn.rollback()
        print(f"Error creating user: {error}")
        return None
    finally:
        if conn:
            cur.close()
            conn.close()

def log_workout(user_id: int, workout_date: date, duration: int, exercises: List[Dict]) -> bool:
    """Logs a workout and its associated exercises as an atomic transaction."""
    conn = get_db_connection()
    if not conn: return False
    cur = conn.cursor()
    try:
        # Insert workout
        cur.execute("INSERT INTO workouts (user_id, workout_date, duration_minutes) VALUES (%s, %s, %s) RETURNING workout_id;", (user_id, workout_date, duration))
        workout_id = cur.fetchone()[0]

        # Prepare and insert exercises
        exercise_records = [(workout_id, ex['name'], ex['sets'], ex['reps'], ex['weight']) for ex in exercises]
        cur.executemany("INSERT INTO exercises (workout_id, exercise_name, sets, reps, weight_lifted_kg) VALUES (%s, %s, %s, %s, %s);", exercise_records)
        
        conn.commit()
        return True
    except (Exception, psycopg2.Error) as error:
        conn.rollback()
        print(f"Error logging workout: {error}")
        return False
    finally:
        if conn:
            cur.close()
            conn.close()

def add_friend(user_id: int, friend_email: str) -> bool:
    """Adds a friend by finding their user_id from an email."""
    conn = get_db_connection()
    if not conn: return False
    cur = conn.cursor()
    try:
        cur.execute("SELECT user_id FROM users WHERE email = %s;", (friend_email,))
        friend_id = cur.fetchone()
        if not friend_id:
            return False # Friend email not found
        
        cur.execute("INSERT INTO friends (user_id, friend_id) VALUES (%s, %s);", (user_id, friend_id[0]))
        conn.commit()
        return True
    except (Exception, psycopg2.Error) as error:
        conn.rollback()
        print(f"Error adding friend: {error}")
        return False
    finally:
        if conn:
            cur.close()
            conn.close()

# READ
def get_user_profile(user_email: str) -> Dict:
    """Fetches user profile data by email."""
    conn = get_db_connection()
    if not conn: return {}
    df = pd.read_sql_query("SELECT * FROM users WHERE email = %s;", conn, params=(user_email,))
    conn.close()
    return df.to_dict('records')[0] if not df.empty else {}
    
def get_workout_history(user_id: int) -> pd.DataFrame:
    """Fetches a detailed history of a user's workouts and exercises."""
    conn = get_db_connection()
    if not conn: return pd.DataFrame()
    query = """
    SELECT 
        w.workout_date, 
        w.duration_minutes, 
        e.exercise_name, 
        e.sets, 
        e.reps, 
        e.weight_lifted_kg
    FROM workouts w
    JOIN exercises e ON w.workout_id = e.workout_id
    WHERE w.user_id = %s
    ORDER BY w.workout_date DESC;
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    conn.close()
    return df

def get_leaderboard_data() -> pd.DataFrame:
    """Fetches data for the leaderboard, ranking users by total workouts."""
    conn = get_db_connection()
    if not conn: return pd.DataFrame()
    query = """
    SELECT 
        u.name, 
        COUNT(w.workout_id) AS total_workouts,
        SUM(w.duration_minutes) AS total_duration
    FROM users u
    JOIN workouts w ON u.user_id = w.user_id
    GROUP BY u.name
    ORDER BY total_workouts DESC;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

# Business Insights - New Dynamic Dashboard Function
def get_dynamic_dashboard_data(group_by: str, metric: str) -> pd.DataFrame:
    """
    Calculates and returns key aggregate metrics based on user selections.
    Note: This is a simplified example. For production, you would need
    more robust validation against SQL injection.
    """
    conn = get_db_connection()
    if not conn:
        return pd.DataFrame()

    query_map = {
        "workout_date": "w.workout_date",
        "exercise_name": "e.exercise_name"
    }
    
    metric_map = {
        "Total Workouts": "COUNT(w.workout_id)",
        "Total Duration (min)": "SUM(w.duration_minutes)",
        "Avg. Duration (min)": "AVG(w.duration_minutes)"
    }
    
    try:
        group_by_col = query_map.get(group_by)
        metric_agg = metric_map.get(metric)

        if not group_by_col or not metric_agg:
            print("Invalid group_by or metric selected.")
            return pd.DataFrame()

        query = f"""
            SELECT
                {group_by_col} AS group_by_column,
                {metric_agg} AS metric_value
            FROM workouts w
            JOIN exercises e ON w.workout_id = e.workout_id
            GROUP BY {group_by_col}
            ORDER BY metric_value DESC;
        """
        df = pd.read_sql_query(query, conn)
        return df
    except Exception as e:
        print(f"Error fetching dynamic dashboard data: {e}")
        return pd.DataFrame()
    finally:
        if conn:
            conn.close()