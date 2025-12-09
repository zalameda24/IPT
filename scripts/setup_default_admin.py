import mysql.connector
from werkzeug.security import generate_password_hash

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  # Change if your MySQL has a password
    'database': 'ipt_project'
}

# Default admin credentials
DEFAULT_EMAIL = 'admin@example.com'
DEFAULT_USERNAME = 'admin'
DEFAULT_PASSWORD = 'Admin@123'

try:
    conn = mysql.connector.connect(**db_config)
    cursor = conn.cursor()
    
    # Hash the password
    hashed_password = generate_password_hash(DEFAULT_PASSWORD)
    
    # Check if admin exists
    cursor.execute('SELECT id FROM users WHERE username = %s', (DEFAULT_USERNAME,))
    admin_exists = cursor.fetchone()
    
    if admin_exists:
        # Update existing admin
        cursor.execute('''
            UPDATE users 
            SET password = %s, email = %s, firstname = 'Admin', lastname = 'User', 
                usertype = 'admin', status = 'active', game_enabled = TRUE
            WHERE username = %s
        ''', (hashed_password, DEFAULT_EMAIL, DEFAULT_USERNAME))
        print("✓ Admin account updated successfully!")
    else:
        # Create new admin
        cursor.execute('''
            INSERT INTO users (username, password, firstname, lastname, email, usertype, status, game_enabled)
            VALUES (%s, %s, 'Admin', 'User', %s, 'admin', 'active', TRUE)
        ''', (DEFAULT_USERNAME, hashed_password, DEFAULT_EMAIL))
        print("✓ Admin account created successfully!")
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print("\n" + "="*50)
    print("DEFAULT ADMIN CREDENTIALS")
    print("="*50)
    print(f"Username: {DEFAULT_USERNAME}")
    print(f"Email: {DEFAULT_EMAIL}")
    print(f"Password: {DEFAULT_PASSWORD}")
    print("="*50)
    print("\nPlease save these credentials in a secure location!")
    print("You can change the password after logging in.")
    
except mysql.connector.Error as err:
    print(f"Error: {err}")
    print("\nMake sure:")
    print("1. MySQL is running")
    print("2. Database 'ipt_project' exists (run database_setup.sql first)")
    print("3. Update db_config if your MySQL credentials are different")
