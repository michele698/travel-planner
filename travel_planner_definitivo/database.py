import sqlite3
import hashlib
import re
from typing import Dict, List


def init_database():
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nome TEXT NOT NULL,
            cognome TEXT NOT NULL,
            eta INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS itinerari (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            citta TEXT NOT NULL,
            data_inizio DATE NOT NULL,
            data_fine DATE NOT NULL,
            interessi TEXT NOT NULL,
            budget INTEGER DEFAULT 0,
            tipo_budget TEXT DEFAULT "A persona",
            ai_itinerario TEXT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Migrazione sicura: aggiunge colonne se il DB esiste già senza di esse
    for col, definition in [
        ("budget", "INTEGER DEFAULT 0"),
        ("tipo_budget", "TEXT DEFAULT 'A persona'"),
        ("ai_itinerario", "TEXT DEFAULT NULL"),
        ("hotel", "TEXT DEFAULT ''"),
        ("num_persone", "INTEGER DEFAULT 1"),
        ("tipo_vacanza", "TEXT DEFAULT 'Piacere'"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE itinerari ADD COLUMN {col} {definition}")
        except Exception:
            pass

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            message TEXT NOT NULL,
            is_user BOOLEAN NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    conn.commit()
    conn.close()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def validate_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None


def register_user(email: str, password: str, nome: str, cognome: str, eta: int) -> bool:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO users (email, password, nome, cognome, eta)
            VALUES (?, ?, ?, ?, ?)
        ''', (email, hash_password(password), nome, cognome, eta))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def authenticate_user(email: str, password: str) -> Dict:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, email, nome, cognome, eta
        FROM users 
        WHERE email = ? AND password = ?
    ''', (email, hash_password(password)))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {'id': user[0], 'email': user[1], 'nome': user[2], 'cognome': user[3], 'eta': user[4]}
    return None


def save_itinerary(user_id: int, citta: str, data_inizio: str, data_fine: str,
                   interessi: str, budget: int = 0, tipo_budget: str = "A persona",
                   hotel: str = "", num_persone: int = 1, tipo_vacanza: str = "Piacere") -> int:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO itinerari (user_id, citta, data_inizio, data_fine, interessi, budget, tipo_budget, hotel, num_persone, tipo_vacanza)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, citta, data_inizio, data_fine, interessi, budget, tipo_budget, hotel, num_persone, tipo_vacanza))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def save_ai_itinerary(itinerary_id: int, ai_text: str):
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE itinerari SET ai_itinerario = ? WHERE id = ?', (ai_text, itinerary_id))
    conn.commit()
    conn.close()


def get_itinerary_by_id(itinerary_id: int) -> Dict:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, citta, data_inizio, data_fine, interessi, budget, tipo_budget,
               ai_itinerario, created_at, hotel, num_persone, tipo_vacanza
        FROM itinerari WHERE id = ?
    ''', (itinerary_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    return {
        'id': row[0], 'citta': row[1], 'data_inizio': row[2], 'data_fine': row[3],
        'interessi': row[4], 'budget': row[5], 'tipo_budget': row[6],
        'ai_itinerario': row[7], 'created_at': row[8],
        'hotel': row[9] or '', 'num_persone': row[10] or 1, 'tipo_vacanza': row[11] or 'Piacere'
    }


def get_user_itineraries(user_id: int) -> List[Dict]:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, citta, data_inizio, data_fine, interessi, budget, tipo_budget,
               ai_itinerario, created_at, hotel, num_persone, tipo_vacanza
        FROM itinerari WHERE user_id = ?
        ORDER BY created_at DESC
    ''', (user_id,))
    itinerari = cursor.fetchall()
    conn.close()
    return [{
        'id': it[0], 'citta': it[1], 'data_inizio': it[2], 'data_fine': it[3],
        'interessi': it[4], 'budget': it[5], 'tipo_budget': it[6],
        'ai_itinerario': it[7], 'created_at': it[8],
        'hotel': it[9] or '', 'num_persone': it[10] or 1, 'tipo_vacanza': it[11] or 'Piacere'
    } for it in itinerari]


def save_chat_message(user_id: int, message: str, is_user: bool):
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO chat_messages (user_id, message, is_user)
        VALUES (?, ?, ?)
    ''', (user_id, message, is_user))
    conn.commit()
    conn.close()


def get_chat_history(user_id: int) -> List[Dict]:
    conn = sqlite3.connect('travel_app.db')
    cursor = conn.cursor()
    cursor.execute('''
        SELECT message, is_user, created_at
        FROM chat_messages 
        WHERE user_id = ?
        ORDER BY created_at ASC
    ''', (user_id,))
    messages = cursor.fetchall()
    conn.close()
    return [{'message': msg[0], 'is_user': bool(msg[1]), 'created_at': msg[2]} for msg in messages]
