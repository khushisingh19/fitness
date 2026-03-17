from flask import Flask, render_template, request, redirect
import pymysql
import pandas as pd
from sklearn.cluster import KMeans

app = Flask(__name__)

# -----------------------------
# DATABASE CONNECTION
# -----------------------------
db = pymysql.connect(
    host="localhost",
    user="root",
    password="12345678",
    database="fitness_system"
)

cursor = db.cursor()


# -----------------------------
# CREATE USERS TABLE
# -----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(100),
    password VARCHAR(100)
)
""")
db.commit()


# -----------------------------
# CREATE ACTIVITIES TABLE
# -----------------------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS activities(
    id INT AUTO_INCREMENT PRIMARY KEY,
    steps INT,
    calories INT,
    duration INT
)
""")
db.commit()


# -----------------------------
# ACHIEVEMENT SYSTEM
# -----------------------------
def get_achievements():

    cursor.execute("SELECT SUM(steps), SUM(calories), SUM(duration) FROM activities")
    data = cursor.fetchone()

    total_steps = data[0] or 0
    total_calories = data[1] or 0
    total_duration = data[2] or 0

    achievements = []

    if total_steps >= 1000:
        achievements.append({
            "icon":"🥉",
            "title":"First Step",
            "desc":"Completed 1,000 steps"
        })

    if total_steps >= 5000:
        achievements.append({
            "icon":"🥈",
            "title":"Active Walker",
            "desc":"Completed 5,000 steps"
        })

    if total_steps >= 10000:
        achievements.append({
            "icon":"🥇",
            "title":"Fitness Hero",
            "desc":"Completed 10,000 steps"
        })

    if total_calories >= 300:
        achievements.append({
            "icon":"🔥",
            "title":"Calorie Burner",
            "desc":"Burned 300 calories"
        })

    if total_duration >= 60:
        achievements.append({
            "icon":"⏱",
            "title":"Workout Master",
            "desc":"Workout for 60 minutes"
        })

    return achievements


# -----------------------------
# HOME PAGE
# -----------------------------
@app.route("/")
def home():
    return render_template("login.html")


# -----------------------------
# LOGIN
# -----------------------------
@app.route("/login", methods=["POST"])
def login():

    email = request.form["email"]
    password = request.form["password"]

    sql = "SELECT * FROM users WHERE email=%s AND password=%s"
    cursor.execute(sql, (email, password))

    user = cursor.fetchone()

    if user:
        return redirect("/dashboard")
    else:
        return "Invalid Email or Password"


# -----------------------------
# DASHBOARD
# -----------------------------
@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


# -----------------------------
# ADD ACTIVITY
# -----------------------------
@app.route("/activity", methods=["GET","POST"])
def activity():

    if request.method == "POST":

        steps = request.form["steps"]
        calories = request.form["calories"]
        duration = request.form["duration"]

        sql = "INSERT INTO activities (steps, calories, duration) VALUES (%s,%s,%s)"
        cursor.execute(sql,(steps,calories,duration))
        db.commit()

        return redirect("/history")

    return render_template("activity.html")


# -----------------------------
# ACTIVITY HISTORY
# -----------------------------
@app.route("/history")
def history():

    cursor.execute("SELECT * FROM activities")
    data = cursor.fetchall()

    return render_template("history.html", activities=data)


# -----------------------------
# AI FITNESS LEVEL
# -----------------------------
@app.route("/fitness_level")
def fitness_level():

    cursor.execute("SELECT steps, calories, duration FROM activities")
    rows = cursor.fetchall()

    data = []

    for row in rows:

        steps = row[0]

        if steps < 4000:
            level = "Beginner"
        elif steps < 8000:
            level = "Intermediate"
        else:
            level = "Advanced"

        data.append((row[0],row[1],row[2],level))

    return render_template("fitness_level.html", data=data)


# -----------------------------
# WORKOUT PLAN
# -----------------------------
@app.route("/workout_plan")
def workout_plan():

    cursor.execute("SELECT steps, calories, duration FROM activities ORDER BY id DESC LIMIT 1")
    data = cursor.fetchone()

    if not data:
        return "No activity data available."

    steps, calories, duration = data

    if steps < 3000:

        level="Beginner"
        plan=[
            "10 min Walking",
            "Light Stretching",
            "Beginner Yoga"
        ]

    elif steps < 7000:

        level="Intermediate"
        plan=[
            "20 min Jogging",
            "Push-ups (3x10)",
            "Squats (3x15)"
        ]

    else:

        level="Advanced"
        plan=[
            "HIIT Workout",
            "Running 30 min",
            "Strength Training"
        ]

    return render_template("workout_plan.html",plan=plan,level=level)


# -----------------------------
# AI RECOMMENDATION
# -----------------------------
@app.route("/recommendation")
def recommendation():

    cursor.execute("SELECT steps, calories, duration FROM activities")
    data = cursor.fetchall()

    if not data:
        return "No activity data available."

    df = pd.DataFrame(data,columns=["steps","calories","duration"])

    kmeans = KMeans(n_clusters=3, random_state=0)
    df["cluster"]=kmeans.fit_predict(df)

    fitness_map={
        0:"Beginner",
        1:"Intermediate",
        2:"Advanced"
    }

    df["fitness_level"]=df["cluster"].map(fitness_map)

    recommendation_map={
        "Beginner":"Walking, Stretching, Light Yoga",
        "Intermediate":"Jogging, Cycling, Strength Training",
        "Advanced":"HIIT, Running, Intense Gym Workout"
    }

    df["workout_recommendation"]=df["fitness_level"].map(recommendation_map)

    df=df.drop(columns=["cluster"])

    records=df.to_dict(orient="records")

    return render_template("recommendation.html",data=records)


# -----------------------------
# FITNESS GRAPH
# -----------------------------
@app.route("/graph")
def graph():

    cursor.execute("SELECT steps, calories, duration FROM activities")
    data=cursor.fetchall()

    steps=[row[0] for row in data]
    calories=[row[1] for row in data]
    duration=[row[2] for row in data]

    labels=list(range(1,len(data)+1))

    return render_template(
        "graph.html",
        steps=steps,
        calories=calories,
        duration=duration,
        labels=labels
    )


# -----------------------------
# ACHIEVEMENTS PAGE
# -----------------------------
@app.route("/achievements")
def achievements():

    achievements=get_achievements()

    return render_template(
        "achievements.html",
        achievements=achievements
    )


# -----------------------------
# REGISTER
# -----------------------------
@app.route("/register",methods=["GET","POST"])
def register():

    if request.method=="POST":

        name=request.form["name"]
        email=request.form["email"]
        password=request.form["password"]

        sql="INSERT INTO users (name,email,password) VALUES (%s,%s,%s)"
        cursor.execute(sql,(name,email,password))
        db.commit()

        return redirect("/")

    return render_template("register.html")


# -----------------------------
# RUN APP
# -----------------------------
if __name__=="__main__":
    app.run(debug=True,port=8000)