from flask import Flask, render_template, request, redirect, url_for, g
import sqlite3
from datetime import datetime

DATABASE = 'instance/todo.sqlite3'

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

def init_db(app):
    import os
    os.makedirs('instance', exist_ok=True)
    db = sqlite3.connect(DATABASE)
    cursor = db.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        done INTEGER DEFAULT 0,
        created_at TEXT
    )''')
    db.commit()
    db.close()

app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev'

@app.route('/')
def index():
    db = get_db()
    cur = db.execute('SELECT * FROM tasks ORDER BY id DESC')
    tasks = cur.fetchall()
    return render_template('index.html', tasks=tasks)

@app.route('/add', methods=['POST'])
def add():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    if title:
        db = get_db()
        db.execute('INSERT INTO tasks (title, description, created_at) VALUES (?, ?, ?)',
                   (title, description, datetime.utcnow().isoformat()))
        db.commit()
    return redirect(url_for('index'))

@app.route('/toggle/<int:id>')
def toggle(id):
    db = get_db()
    cur = db.execute('SELECT done FROM tasks WHERE id=?', (id,))
    row = cur.fetchone()
    if row:
        new = 0 if row['done'] else 1
        db.execute('UPDATE tasks SET done=? WHERE id=?', (new, id))
        db.commit()
    return redirect(url_for('index'))


@app.route('/api/tasks', methods=['GET'])
def api_list_tasks():
    db = get_db()
    cur = db.execute('SELECT id, title, description, done, created_at FROM tasks ORDER BY id DESC')
    rows = cur.fetchall()
    tasks = [dict(r) for r in rows]
    from flask import jsonify
    return jsonify(tasks)


@app.route('/api/tasks', methods=['POST'])
def api_create_task():
    from flask import jsonify
    data = request.get_json() or {}
    title = (data.get('title') or '').strip()
    description = (data.get('description') or '').strip()
    if not title:
        return jsonify({'error': 'title required'}), 400
    db = get_db()
    cur = db.execute('INSERT INTO tasks (title, description, created_at) VALUES (?, ?, ?)',
                    (title, description, datetime.utcnow().isoformat()))
    db.commit()
    task_id = cur.lastrowid
    return jsonify({'id': task_id, 'title': title, 'description': description}), 201

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

if __name__ == '__main__':
    init_db(app)
    app.run(debug=True)
