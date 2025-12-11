from flask import Flask, render_template, request, session, redirect, url_for, jsonify, flash
from flask_session import Session
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
from datetime import datetime, timedelta
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# Database Configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'ipt_project'
}

# Email Configuration (Change these to your email settings)
SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587
SENDER_EMAIL = 'your-email@gmail.com'
SENDER_PASSWORD = 'your-app-password'

def get_db_connection():
    """Create and return a database connection"""
    try:
        connection = mysql.connector.connect(**db_config)
        return connection
    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
        return None

def send_otp_email(email, otp):
    """Send OTP to user email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = SENDER_EMAIL
        msg['To'] = email
        msg['Subject'] = 'Your OTP Verification Code'
        
        body = f"""
        <html>
            <body>
                <h2>Email Verification</h2>
                <p>Your OTP code is: <strong>{otp}</strong></p>
                <p>This code will expire in 10 minutes.</p>
                <p>If you didn't request this, please ignore this email.</p>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email Error: {e}")
        return False

def generate_otp():
    """Generate a 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

def login_required(f):
    """Decorator to check if user is logged in"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or not session['loggedin']:
            flash('Please login first', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to check if user is admin"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'loggedin' not in session or session.get('usertype') != 'admin':
            flash('Admin access required', 'danger')
            return redirect(url_for('user_dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Home page"""
    if 'loggedin' in session and session['loggedin']:
        if session.get('usertype') == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('user_dashboard'))
    
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required', 'danger')
            return redirect(url_for('login'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('login'))
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cursor.fetchone()
            
            if user and check_password_hash(user['password'], password):
                if user['status'] == 'inactive':
                    flash('Your account is inactive. Please contact admin.', 'warning')
                    return redirect(url_for('login'))
                
                session['loggedin'] = True
                session['username'] = user['username']
                session['usertype'] = user['usertype']
                session['user_id'] = user['id']
                session['firstname'] = user['firstname']
                
                if user['usertype'] == 'admin':
                    flash(f'Welcome Admin {user["firstname"]}!', 'success')
                    return redirect(url_for('admin_dashboard'))
                else:
                    flash(f'Welcome {user["firstname"]}!', 'success')
                    return redirect(url_for('user_dashboard'))
            else:
                flash('Invalid username or password', 'danger')
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register new user"""
    if request.method == 'POST':
        firstname = request.form.get('firstname')
        middlename = request.form.get('middlename', '')
        lastname = request.form.get('lastname')
        birthday = request.form.get('birthday')
        contact = request.form.get('contact')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        # Validation
        if not all([firstname, lastname, email, username, password]):
            flash('All required fields must be filled', 'danger')
            return redirect(url_for('register'))
        
        if password != confirm_password:
            flash('Passwords do not match', 'danger')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters', 'danger')
            return redirect(url_for('register'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('register'))
        
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, email))
            if cursor.fetchone():
                flash('Username or email already exists', 'danger')
                return redirect(url_for('register'))
            
            # Generate and send OTP
            otp = generate_otp()
            otp_expiry = datetime.now() + timedelta(minutes=10)
            
            if send_otp_email(email, otp):
                session['temp_user'] = {
                    'firstname': firstname,
                    'middlename': middlename,
                    'lastname': lastname,
                    'birthday': birthday,
                    'contact': contact,
                    'email': email,
                    'username': username,
                    'password': generate_password_hash(password)
                }
                session['otp'] = otp
                session['otp_expiry'] = otp_expiry.isoformat()
                session['otp_attempts'] = 0
                
                flash('OTP sent to your email', 'success')
                return redirect(url_for('verify_otp'))
            else:
                flash('Failed to send OTP. Please try again.', 'danger')
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('register.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    """Verify OTP and complete registration"""
    if 'temp_user' not in session:
        flash('Please register first', 'warning')
        return redirect(url_for('register'))
    
    if request.method == 'POST':
        otp_input = request.form.get('otp')
        
        if datetime.fromisoformat(session['otp_expiry']) < datetime.now():
            flash('OTP has expired', 'danger')
            session.clear()
            return redirect(url_for('register'))
        
        if session['otp_attempts'] > 3:
            flash('Too many attempts. Please register again.', 'danger')
            session.clear()
            return redirect(url_for('register'))
        
        if otp_input == session['otp']:
            conn = get_db_connection()
            if conn is None:
                flash('Database connection error', 'danger')
                return redirect(url_for('register'))
            
            cursor = conn.cursor()
            try:
                user = session['temp_user']
                cursor.execute('''
                    INSERT INTO users (firstname, middlename, lastname, birthday, contact, email, username, password, usertype, status, game_enabled)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    user['firstname'],
                    user['middlename'],
                    user['lastname'],
                    user['birthday'],
                    user['contact'],
                    user['email'],
                    user['username'],
                    user['password'],
                    'user',
                    'active',
                    True
                ))
                conn.commit()
                
                flash('Account created successfully! Please login.', 'success')
                session.clear()
                return redirect(url_for('login'))
            except mysql.connector.Error as err:
                flash(f'Database error: {err}', 'danger')
            finally:
                cursor.close()
                conn.close()
        else:
            session['otp_attempts'] = session.get('otp_attempts', 0) + 1
            flash('Invalid OTP', 'danger')
    
    return render_template('verify_otp.html')

@app.route('/user/dashboard')
@login_required
def user_dashboard():
    """User dashboard"""
    if session['usertype'] != 'user':
        return redirect(url_for('admin_dashboard'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('dashboard_user.html', user=None, games=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        games = [
            {'id': 1, 'name': 'Retro Game', 'description': 'Classic Tkinter Retro Game', 'enabled': user['game_enabled']}
        ]
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        games = []
    finally:
        cursor.close()
        conn.close()
    
    return render_template('dashboard_user.html', user=user, games=games)

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    """Admin dashboard"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('dashboard_admin.html', user_count=0, active_users=0)
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT COUNT(*) as count FROM users')
        user_count = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM users WHERE status = %s', ('active',))
        active_users = cursor.fetchone()['count']
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        user_count = 0
        active_users = 0
    finally:
        cursor.close()
        conn.close()
    
    return render_template('dashboard_admin.html', user_count=user_count, active_users=active_users)

@app.route('/admin/users')
@login_required
@admin_required
def admin_users():
    """Admin users management"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('admin_users.html', users=[])
    
    cursor = conn.cursor(dictionary=True)
    search = request.args.get('search', '')
    
    try:
        if search:
            cursor.execute('''
                SELECT * FROM users 
                WHERE username LIKE %s OR email LIKE %s OR firstname LIKE %s
                ORDER BY id DESC
            ''', (f'%{search}%', f'%{search}%', f'%{search}%'))
        else:
            cursor.execute('SELECT * FROM users ORDER BY id DESC')
        
        users = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        users = []
    finally:
        cursor.close()
        conn.close()
    
    return render_template('admin_users.html', users=users, search=search)

@app.route('/api/user/<int:user_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
@admin_required
def manage_user(user_id):
    """API for user management"""
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'GET':
            cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))
            user = cursor.fetchone()
            if user:
                return jsonify(user)
            return jsonify({'error': 'User not found'}), 404
        
        elif request.method == 'PUT':
            data = request.get_json()
            
            # Handle game_enabled as boolean/integer properly
            game_enabled = 1 if data.get('game_enabled') else 0
            
            # Handle null values for optional fields properly
            birthday = data.get('birthday') if data.get('birthday') else None
            middlename = data.get('middlename', '') or ''
            contact = data.get('contact', '') or ''
            
            cursor.execute('''
                UPDATE users SET
                firstname = %s, middlename = %s, lastname = %s,
                birthday = %s, contact = %s, email = %s,
                status = %s, game_enabled = %s
                WHERE id = %s
            ''', (
                data.get('firstname', '').strip(),
                middlename.strip(),
                data.get('lastname', '').strip(),
                birthday,
                contact.strip(),
                data.get('email', '').strip(),
                data.get('status', 'active'),
                game_enabled,
                user_id
            ))
            conn.commit()
            return jsonify({'message': 'User updated successfully', 'success': True}), 200
        
        elif request.method == 'DELETE':
            cursor.execute('DELETE FROM users WHERE id = %s AND usertype = %s', (user_id, 'user'))
            conn.commit()
            
            if cursor.rowcount > 0:
                return jsonify({'message': 'User deleted successfully', 'success': True}), 200
            return jsonify({'error': 'User not found or is admin'}), 404
    
    except mysql.connector.Error as err:
        conn.rollback()
        print(f"Database error: {err}")
        return jsonify({'error': f'Database error: {str(err)}'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """User profile page"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user_dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        if request.method == 'POST':
            firstname = request.form.get('firstname')
            middlename = request.form.get('middlename', '')
            lastname = request.form.get('lastname')
            birthday = request.form.get('birthday')
            contact = request.form.get('contact')
            
            if not all([firstname, lastname, contact]):
                flash('All required fields must be filled', 'danger')
                return redirect(url_for('profile'))
            
            cursor.execute('''
                UPDATE users SET
                firstname = %s, middlename = %s, lastname = %s,
                birthday = %s, contact = %s
                WHERE id = %s
            ''', (firstname, middlename, lastname, birthday, contact, session['user_id']))
            
            conn.commit()
            session['firstname'] = firstname
            flash('Profile updated successfully', 'success')
            return redirect(url_for('profile'))
        
        cursor.execute('SELECT * FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
    
    except mysql.connector.Error as err:
        flash(f'Database error: {err}', 'danger')
        user = None
    finally:
        cursor.close()
        conn.close()
    
    return render_template('profile.html', user=user)

@app.route('/admin/profile/<int:user_id>')
@login_required
@admin_required
def admin_profile(user_id):
    """Admin view user profile"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('admin_users'))
    
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            flash('User not found', 'danger')
            return redirect(url_for('admin_users'))
    
    except mysql.connector.Error as err:
        flash(f'Database error: {err}', 'danger')
        user = None
    finally:
        cursor.close()
        conn.close()
    
    return render_template('admin_profile.html', user=user)

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out', 'info')
    return redirect(url_for('login'))

@app.route('/admin/add-user', methods=['GET', 'POST'])
@login_required
@admin_required
def add_user():
    """Admin add new user"""
    if request.method == 'POST':
        firstname = request.form.get('firstname')
        middlename = request.form.get('middlename', '')
        lastname = request.form.get('lastname')
        birthday = request.form.get('birthday')
        contact = request.form.get('contact')
        email = request.form.get('email')
        username = request.form.get('username')
        password = generate_password_hash(request.form.get('password', 'default123'))
        
        if not all([firstname, lastname, email, username]):
            flash('All required fields must be filled', 'danger')
            return redirect(url_for('add_user'))
        
        conn = get_db_connection()
        if conn is None:
            flash('Database connection error', 'danger')
            return redirect(url_for('add_user'))
        
        cursor = conn.cursor()
        try:
            cursor.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, email))
            if cursor.fetchone():
                flash('Username or email already exists', 'danger')
                return redirect(url_for('add_user'))
            
            cursor.execute('''
                INSERT INTO users (firstname, middlename, lastname, birthday, contact, email, username, password, usertype, status, game_enabled)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''', (firstname, middlename, lastname, birthday, contact, email, username, password, 'user', 'active', True))
            
            conn.commit()
            flash('User added successfully', 'success')
            return redirect(url_for('admin_users'))
        except mysql.connector.Error as err:
            flash(f'Database error: {err}', 'danger')
        finally:
            cursor.close()
            conn.close()
    
    return render_template('add_user.html')

@app.route('/play-game')
@login_required
def play_game():
    """Launch the retro platformer game"""
    if session['usertype'] != 'user':
        flash('Only regular users can play games', 'danger')
        return redirect(url_for('user_dashboard'))
    
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return redirect(url_for('user_dashboard'))
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT game_enabled FROM users WHERE id = %s', (session['user_id'],))
        user = cursor.fetchone()
        
        if not user or not user['game_enabled']:
            flash('Games are disabled for your account', 'danger')
            return redirect(url_for('user_dashboard'))
        
        from game.retro_platformer import RetroGame
        import tkinter as tk
        
        user_data = {
            'user_id': session['user_id'],
            'username': session['username']
        }
        
        root = tk.Tk()
        game = RetroGame(root, user_data)
        root.mainloop()
        
        flash('Game session ended', 'info')
        return redirect(url_for('user_dashboard'))
    
    except Exception as e:
        flash(f'Error launching game: {str(e)}', 'danger')
        return redirect(url_for('user_dashboard'))
    finally:
        cursor.close()
        conn.close()

@app.route('/leaderboard')
@login_required
def leaderboard():
    """Display game leaderboard"""
    conn = get_db_connection()
    if conn is None:
        flash('Database connection error', 'danger')
        return render_template('leaderboard.html', leaders=[])
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('''
            SELECT gl.rank_position, u.username, u.firstname, gl.highest_score, gl.highest_level, 
                   gl.total_coins, gl.total_games_played, gl.achieved_date
            FROM game_leaderboard gl
            JOIN users u ON gl.user_id = u.id
            ORDER BY gl.rank_position ASC
            LIMIT 20
        ''')
        leaders = cursor.fetchall()
    except mysql.connector.Error as err:
        print(f"Error: {err}")
        leaders = []
    finally:
        cursor.close()
        conn.close()
    
    return render_template('leaderboard.html', leaders=leaders)

@app.route('/api/game/save', methods=['POST'])
@login_required
def save_game_progress():
    """Save game progress"""
    if session['usertype'] != 'user':
        return jsonify({'error': 'Only users can save game progress'}), 403
    
    data = request.get_json()
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO game_progress (user_id, current_level, current_score, total_jumps, coins_collected)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            current_level = VALUES(current_level),
            current_score = VALUES(current_score),
            total_jumps = VALUES(total_jumps),
            coins_collected = VALUES(coins_collected),
            save_timestamp = CURRENT_TIMESTAMP
        ''', (
            session['user_id'],
            data.get('level', 1),
            data.get('score', 0),
            data.get('jumps', 0),
            data.get('coins', 0)
        ))
        conn.commit()
        return jsonify({'success': True, 'message': 'Game saved'}), 200
    except mysql.connector.Error as err:
        return jsonify({'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/game/load', methods=['GET'])
@login_required
def load_game_progress():
    """Load game progress"""
    if session['usertype'] != 'user':
        return jsonify({'error': 'Only users can load game progress'}), 403
    
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM game_progress WHERE user_id = %s', (session['user_id'],))
        progress = cursor.fetchone()
        if progress:
            return jsonify(progress), 200
        return jsonify({'level': 1, 'score': 0, 'jumps': 0, 'coins': 0}), 200
    except mysql.connector.Error as err:
        return jsonify({'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/game/session', methods=['POST'])
@login_required
def end_game_session():
    """Record game session"""
    if session['usertype'] != 'user':
        return jsonify({'error': 'Only users can record sessions'}), 403
    
    data = request.get_json()
    conn = get_db_connection()
    if conn is None:
        return jsonify({'error': 'Database connection error'}), 500
    
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO game_sessions (user_id, username, level_reached, score, coins_collected, enemies_defeated, duration_seconds, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ''', (
            session['user_id'],
            session['username'],
            data.get('level', 1),
            data.get('score', 0),
            data.get('coins', 0),
            data.get('enemies', 0),
            data.get('duration', 0),
            data.get('status', 'quit')
        ))
        conn.commit()
        
        # Update leaderboard
        cursor.execute('''
            SELECT highest_score FROM game_leaderboard WHERE user_id = %s
        ''', (session['user_id'],))
        result = cursor.fetchone()
        
        if result and result[0] < data.get('score', 0):
            cursor.execute('''
                UPDATE game_leaderboard SET highest_score = %s, highest_level = %s, 
                total_coins = %s, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = %s
            ''', (data.get('score', 0), data.get('level', 1), data.get('coins', 0), session['user_id']))
        else:
            cursor.execute('''
                INSERT INTO game_leaderboard (user_id, username, highest_score, highest_level, total_coins, total_games_played)
                VALUES (%s, %s, %s, %s, %s, 1)
                ON DUPLICATE KEY UPDATE total_games_played = total_games_played + 1
            ''', (session['user_id'], session['username'], data.get('score', 0), data.get('level', 1), data.get('coins', 0)))
        
        conn.commit()
        return jsonify({'success': True, 'message': 'Session recorded'}), 200
    except mysql.connector.Error as err:
        return jsonify({'error': str(err)}), 500
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    app.run(debug=True)
