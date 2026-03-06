from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
import os
from dotenv import load_dotenv
from supabase import create_client
from datetime import datetime, timedelta
from module1.utils import geocode_location
import uuid
import requests
import traceback
import random
import time
from werkzeug.security import generate_password_hash, check_password_hash
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature



# Initialize Flask app
load_dotenv()

app = Flask(
    __name__,
    template_folder='dashboard',
    static_folder='dashboard/static'
)
app.secret_key = os.getenv('SECRET_KEY', 'supersecretkey')
# After app = Flask(...) and app.secret_key is set:
serializer = URLSafeTimedSerializer(app.secret_key)


# Initialize Mail
mail = Mail()
def init_mail(app):
    app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USE_SSL'] = False
    app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
    app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')
    app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', app.config['MAIL_USERNAME'])
    mail.init_app(app)

init_mail(app)

# Supabase client
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_API_KEY = os.getenv('SUPABASE_API_KEY')
supabase = create_client(SUPABASE_URL, SUPABASE_API_KEY)

GEOAPIFY_API_KEY = os.getenv('GEOAPIFY_API_KEY')
ADMIN_FEEDBACK_EMAIL = "instatrack36@gmail.com"

# Utility functions

def generate_tracking_number():
    return "INS" + uuid.uuid4().hex[:9].upper()

def calculate_distance(lat1, lon1, lat2, lon2):
    from math import radians, cos, sin, asin, sqrt
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    r = 6371
    return c * r

def format_duration(seconds):
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    parts = []
    if h > 0:
        parts.append(f"{h} hour{'s' if h != 1 else ''}")
    if m > 0:
        parts.append(f"{m} minute{'s' if m != 1 else ''}")
    if s > 0 and h == 0:
        parts.append(f"{s} second{'s' if s != 1 else ''}")
    return ' '.join(parts) if parts else '0 seconds'

def get_live_travel_time_from_geoapify(orig_lat, orig_lon, dest_lat, dest_lon):
    url = f"https://api.geoapify.com/v1/routing?waypoints={orig_lat},{orig_lon}|{dest_lat},{dest_lon}&mode=drive&apiKey={GEOAPIFY_API_KEY}"
    response = requests.get(url)
    if response.status_code != 200:
        return 0
    data = response.json()
    try:
        return int(data["features"][0]["properties"]["route"]["time"])
    except (KeyError, IndexError, TypeError, ValueError):
        return 0

def send_email(to_email, subject, text_body, html_body=None):
    msg = Message(subject, recipients=[to_email])
    msg.body = text_body
    if html_body:
        msg.html = html_body
    mail.send(msg)

# Login required decorator
def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Routes

# Show login page and handle login POST
@app.route("/", methods=['GET', 'POST'])
@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        resp = supabase.table('users').select('*').eq('email', email).execute()
        if resp.data and len(resp.data) == 1:
            user = resp.data[0]
            if check_password_hash(user['password_hash'], password):
                session['user'] = {'email': user['email'], 'name': user['name']}
                flash('Logged in successfully.', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Incorrect password.', 'danger')
        else:
            flash('Email not found.', 'danger')

    return render_template('login.html')


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route("/dashboard", methods=['GET', 'POST'])
@login_required
def dashboard():
    error = None
    summary = None
    if request.method == "POST":
        try:
            origin_input = request.form.get('origin', '').strip()
            destination_input = request.form.get('destination', '').strip()
            delivery_service = request.form.get('delivery_service', '').strip().lower()

            if not origin_input or not destination_input or not delivery_service:
                raise ValueError("Please fill in all fields.")

            if delivery_service == 'food delivery':
                prep_time_sec = 30 * 60
            elif delivery_service in ('flipkart', 'amazon service'):
                prep_time_sec = 3 * 3600
            elif delivery_service == 'uber':
                prep_time_sec = 20 * 60
            else:
                prep_time_sec = 15 * 60

            origin_lat, origin_lon, origin_city = geocode_location(origin_input)
            destination_lat, destination_lon, destination_city = geocode_location(destination_input)

            if None in (origin_lat, origin_lon, destination_lat, destination_lon):
                raise ValueError("Failed to geocode origin or destination. Please check your inputs.")

            distance_km = calculate_distance(origin_lat, origin_lon, destination_lat, destination_lon)
            live_travel_time_sec = get_live_travel_time_from_geoapify(origin_lat, origin_lon, destination_lat, destination_lon)

            if live_travel_time_sec == 0:
                avg_speed_kmph = 40
                live_travel_time_sec = int((distance_km / avg_speed_kmph) * 3600)

            predicted_eta_sec = prep_time_sec + live_travel_time_sec
            created_at = datetime.now()
            created_at_iso = created_at.isoformat()
            tracking_number = generate_tracking_number()

            delivery_data = {
                'tracking_number': tracking_number,
                'origin_lat': origin_lat,
                'origin_lon': origin_lon,
                'destination_lat': destination_lat,
                'destination_lon': destination_lon,
                'status': 'in_progress',
                'created_at': created_at_iso,
                'started_at': created_at_iso,
                'predicted_eta_seconds': predicted_eta_sec
            }

            resp = supabase.table("deliveries").insert(delivery_data).execute()
            if getattr(resp, 'error', None):
                raise RuntimeError(f"Supabase insert error: {resp.error}")

            delivery_id = resp.data[0].get('delivery_id') if resp.data and 'delivery_id' in resp.data[0] else None
            if not delivery_id:
                raise RuntimeError("No delivery ID returned from insert.")

            gps_data = {
                "delivery_id": delivery_id,
                "latitude": origin_lat,
                "longitude": origin_lon,
            }

            gps_resp = supabase.table("gps_updates").insert(gps_data).execute()
            if getattr(gps_resp, 'error', None):
                raise RuntimeError(f"Supabase GPS insert error: {gps_resp.error}")

            eta_time = created_at + timedelta(seconds=predicted_eta_sec)
            predicted_eta_str = format_duration(predicted_eta_sec)
            travel_time_str = format_duration(live_travel_time_sec)

            summary = {
                "tracking_number": tracking_number,
                "origin_coordinates": (origin_lat, origin_lon),
                "origin_city": origin_city,
                "destination_coordinates": (destination_lat, destination_lon),
                "destination_city": destination_city,
                "predicted_eta_str": predicted_eta_str,
                "predicted_total_sec": predicted_eta_sec,
                "start_time": created_at.strftime("%I:%M:%S %p"),
                "start_date": created_at.strftime("%Y-%m-%d"),
                "eta_time": eta_time.strftime("%I:%M:%S %p"),
                "arrival_date": eta_time.strftime("%Y-%m-%d"),
                "distance_km": f"{distance_km:.2f} km",
                "travel_time_str": travel_time_str,
                "delivery_id": delivery_id,
            }

        except Exception as e:
            error = f"Error: {str(e)}"
            print("Error during delivery submission:", e)
            print(traceback.format_exc())

    return render_template("dashboard.html", summary=summary, error=error)


@app.route("/complete/<int:delivery_id>", methods=["POST"])
@login_required
def complete_delivery(delivery_id):
    try:
        completed_at = datetime.now().isoformat()
        delivery_resp = supabase.table("deliveries").update(
            {"status": "completed", "completed_at": completed_at}
        ).eq("delivery_id", delivery_id).execute()
        if getattr(delivery_resp, "error", None):
            raise RuntimeError(f"Supabase update error: {delivery_resp.error}")
        return redirect(url_for('feedback', delivery_id=delivery_id))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/feedback/<int:delivery_id>", methods=["GET", "POST"])
@login_required
def feedback(delivery_id):
    # Fetch delivery info to get tracking_number
    delivery_resp = supabase.table("deliveries").select("*").eq("delivery_id", delivery_id).execute()
    delivery_info = delivery_resp.data[0] if delivery_resp.data and len(delivery_resp.data) > 0 else None
    if not delivery_info:
        return "<h3 style='color:#e34836;text-align:center;margin-top:40px;'>Delivery not found.</h3>"

    tracking_number = delivery_info.get('tracking_number')
    if not tracking_number:
        return "<h3 style='color:#e34836;text-align:center;margin-top:40px;'>Tracking number missing.</h3>"

    # Check if feedback already exists for this tracking number
    feedback_resp = supabase.table("feedback").select("*").eq("tracking_number", tracking_number).execute()
    feedback_exists = feedback_resp.data and len(feedback_resp.data) > 0

    if feedback_exists:
        # Feedback already submitted, show message
        return "<h3 style='color:#2976bd;text-align:center;margin-top:40px;'>Feedback for this delivery has already been submitted. Thank you!</h3>"

    if request.method == "POST":
        star = request.form.get("star")
        comments = request.form.get("comments", "")

        feedback_data = {
            "tracking_number": tracking_number,
            "delivery_id": delivery_id,
            "star": star,
            "comments": comments,
            "submitted_at": datetime.now().isoformat()
        }

        resp = supabase.table("feedback").insert(feedback_data).execute()
        if getattr(resp, 'error', None):
            return "<h3 style='color:#e34836;text-align:center;margin-top:40px;'>Failed to save feedback. Please try again later.</h3>"

        # Optional: send feedback email notification
        subject = f"Delivery Feedback Received - {tracking_number}"
        body = (
            f"Delivery ID: {delivery_id}\n"
            f"Tracking Number: {tracking_number}\n"
            f"Rating: {star} stars\n"
            f"Comments: {comments}"
        )
        send_email(
            to_email=ADMIN_FEEDBACK_EMAIL,
            subject=subject,
            text_body=body
        )

        return "<h3 style='color:#2976bd;text-align:center;margin-top:40px;'>Thank you for your feedback!</h3>"

    return render_template("feedback.html", tracking_number=tracking_number)



def send_otp_email(name, email, otp):
    subject = "Your InstaTrack OTP Code"
    text_body = f"""Hello {name},

Welcome to InstaTrack!

Your one-time password (OTP) is: {otp}
This code is required to verify your identity.

This OTP will expire after 10 minutes.
- If you did not request this code, please contact our support team immediately.

Thank you for helping us keep your account secure!

Best,
InstaTrack Team
"""
    send_email(to_email=email, subject=subject, text_body=text_body)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        name = request.form.get('name')
        password = request.form.get('password')

        # Generate OTP and expiry timestamp (10 minutes)
        otp = str(random.randint(100000, 999999))
        expiry = time.time() + 600

        # Save user info and OTP in session temporarily
        session['pending_user'] = {
            'email': email,
            'name': name,
            'password': password,
            'otp': otp,
            'otp_expiry': expiry
        }

        # Send OTP email with improved formatted message
        send_otp_email(name=name, email=email, otp=otp)

        flash('OTP sent to your email. Please check your inbox.', 'info')
        return redirect(url_for('verify_otp'))

    return render_template('register.html')

@app.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    pending = session.get('pending_user')
    if not pending:
        flash('No registration in progress. Please register first.', 'warning')
        return redirect(url_for('register'))

    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        email = request.form.get('email')

        if email != pending.get('email'):
            flash('Email does not match registration email.', 'danger')
            return redirect(url_for('verify_otp'))

        if time.time() > pending.get('otp_expiry', 0):
            session.pop('pending_user')
            flash('OTP expired. Please register again.', 'danger')
            return redirect(url_for('register'))

        if entered_otp == pending.get('otp'):
            hashed_password = generate_password_hash(pending['password'])
            user_data = {
                'email': pending['email'],
                'name': pending['name'],
                'password_hash': hashed_password
            }
            resp = supabase.table("users").insert(user_data).execute()
            if getattr(resp, 'error', None):
                flash("Error saving user data. Please try again.", "danger")
                return redirect(url_for('register'))
            session.pop('pending_user')
            flash('Registration successful. Please log in.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Invalid OTP. Please try again.', 'danger')

    return render_template('otp_form.html', email=pending.get('email', ''))


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name')
        # Add update to DB or session as needed
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('profile'))

    user = session.get('user', {'email': 'guest@example.com', 'name': 'Guest'})
    return render_template('profile.html', user=user)


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/aboutus')
def aboutus():
    return render_template('aboutus.html')

@app.route('/reset_password_otp', methods=['GET', 'POST'])
def reset_password_otp():
    if request.method == 'POST':
        entered_otp = request.form.get('otp')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')

        # Check OTP validity
        if 'reset_otp' not in session or 'reset_email' not in session or 'reset_otp_expiry' not in session:
            flash('OTP expired or invalid. Please request again.', 'danger')
            return redirect(url_for('forgot_password'))

        if time.time() > session['reset_otp_expiry']:
            flash('OTP expired. Please request again.', 'danger')
            return redirect(url_for('forgot_password'))

        if entered_otp != session['reset_otp']:
            flash('Invalid OTP. Please try again.', 'danger')
            return render_template('reset_password_otp.html')

        if new_password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('reset_password_otp.html')

        # Hash and save new password
        hashed_pw = generate_password_hash(new_password)

        resp = supabase.table('users').update({'password_hash': hashed_pw}).eq('email', session['reset_email']).execute()
        if getattr(resp, 'error', None):
            flash('Failed to reset password. Please try later.', 'danger')
            return render_template('reset_password_otp.html')

        # Clear OTP session
        session.pop('reset_otp', None)
        session.pop('reset_email', None)
        session.pop('reset_otp_expiry', None)

        flash('Password reset successfully. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('reset_password_otp.html')


import random
import time

@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        # Check if user exists
        resp = supabase.table('users').select('*').eq('email', email).execute()
        if not resp.data:
            flash('If this email is registered, an OTP has been sent.', 'info')
            return redirect(url_for('forgot_password'))

        user = resp.data[0]

        # Generate a 6-digit OTP
        otp = str(random.randint(100000, 999999))

        # Store OTP & expiry (here using session)
        session['reset_otp'] = otp
        session['reset_email'] = email
        session['reset_otp_expiry'] = time.time() + 600  # 10 minutes expiry

        # Email OTP code instead of a reset link
        subject = "Your InstaTrack Password Reset OTP"
        text_body = f"""Hello {user.get('name', '')},

Your password reset OTP is: {otp}
This code will expire in 10 minutes.

If you did not request this, please ignore this email.

Best,
InstaTrack Team
"""

        send_email(to_email=email, subject=subject, text_body=text_body)
        flash('If this email is registered, an OTP has been sent.', 'info')
        return redirect(url_for('reset_password_otp'))  # New OTP verification route

    return render_template('forgot_password.html')


if __name__ == "__main__":
    app.run(debug=True)
