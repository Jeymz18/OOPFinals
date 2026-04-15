from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_mysqldb import MySQL
from datetime import date
import bcrypt

app = Flask(__name__)
app.secret_key = 'app_bible_secret_key'

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'app_bible'

mysql = MySQL(app)

VERSES = [
    {
        "text": "For God so loved the world that he gave his one and only Son, that whoever believes in him shall not perish but have eternal life.",
        "reference": "John 3:16"
    },
    {
        "text": "I can do all things through Christ who strengthens me.",
        "reference": "Philippians 4:13"
    },
    {
        "text": "The Lord is my shepherd, I lack nothing.",
        "reference": "Psalm 23:1"
    },
    {
        "text": "Trust in the Lord with all your heart and lean not on your own understanding.",
        "reference": "Proverbs 3:5"
    },
    {
        "text": "Be strong and courageous. Do not be afraid; do not be discouraged, for the Lord your God will be with you wherever you go.",
        "reference": "Joshua 1:9"
    },
    {
        "text": "And we know that in all things God works for the good of those who love him.",
        "reference": "Romans 8:28"
    },
    {
        "text": "The Lord is my light and my salvation — whom shall I fear?",
        "reference": "Psalm 27:1"
    },
    {
        "text": "Come to me, all you who are weary and burdened, and I will give you rest.",
        "reference": "Matthew 11:28"
    },
    {
        "text": "Do not be anxious about anything, but in every situation, by prayer and petition, present your requests to God.",
        "reference": "Philippians 4:6"
    },
    {
        "text": "For I know the plans I have for you, declares the Lord, plans to prosper you and not to harm you.",
        "reference": "Jeremiah 29:11"
    }
]

def create_tables():
    cur = mysql.connection.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) NOT NULL UNIQUE,
            password VARCHAR(255) NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS reflections (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            verse TEXT NOT NULL,
            reflection TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS bookmarks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            verse TEXT NOT NULL,
            reference VARCHAR(100) NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    mysql.connection.commit()
    cur.close()


@app.route('/')
def index():
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('register'))

        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        cur = mysql.connection.cursor()
        try:
            cur.execute("INSERT INTO users (username, password) VALUES (%s, %s)",
                        (username, hashed))
            mysql.connection.commit()
            flash('Account created! Please login.', 'success')
            return redirect(url_for('login'))
        except:
            flash('Username already exists!', 'danger')
        finally:
            cur.close()

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and bcrypt.checkpw(password.encode('utf-8'), user[2].encode('utf-8')):
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'danger')

    return render_template('login.html')


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Verse based on date — magbabago every day!
    today = date.today()
    day_number = int(today.strftime('%j'))
    verse = VERSES[day_number % len(VERSES)]

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'reflect':
            verse_text = request.form['verse']
            reflection = request.form['reflection']
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO reflections (user_id, verse, reflection) VALUES (%s, %s, %s)",
                        (session['user_id'], verse_text, reflection))
            mysql.connection.commit()
            cur.close()
            flash('Reflection saved!', 'success')

        elif action == 'bookmark':
            verse_text = request.form['verse']
            reference = request.form['reference']
            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO bookmarks (user_id, verse, reference) VALUES (%s, %s, %s)",
                        (session['user_id'], verse_text, reference))
            mysql.connection.commit()
            cur.close()
            flash('Verse bookmarked!', 'success')

    return render_template('dashboard.html', verse=verse)


@app.route('/reflections')
def reflections():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT verse, reflection, created_at FROM reflections WHERE user_id = %s ORDER BY created_at DESC",
                (session['user_id'],))
    all_reflections = cur.fetchall()
    cur.close()

    return render_template('reflections.html', reflections=all_reflections)


@app.route('/bookmarks')
def bookmarks():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    cur = mysql.connection.cursor()
    cur.execute("SELECT verse, reference FROM bookmarks WHERE user_id = %s",
                (session['user_id'],))
    all_bookmarks = cur.fetchall()
    cur.close()

    return render_template('bookmarks.html', bookmarks=all_bookmarks)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        create_tables()
    app.run(debug=True)