import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'local_ebgr.db')


def get_connection():
    """Buka koneksi ke SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Inisialisasi tabel jika belum ada."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    c = conn.cursor()

    c.execute('''
        CREATE TABLE IF NOT EXISTS tamu (
            id_tamu         TEXT PRIMARY KEY,
            nama            TEXT NOT NULL,
            nik             TEXT,
            periode_akses   TEXT,
            status          TEXT DEFAULT 'registered',
            foto_dir_path   TEXT,
            embedding_1     TEXT,
            embedding_2     TEXT,
            embedding_3     TEXT,
            checked_in_at   DATETIME,
            checked_out_at  DATETIME,
            duration_visit  TEXT
        )
    ''')

    c.execute('''
        CREATE TABLE IF NOT EXISTS log_verifikasi (
            id_log              INTEGER PRIMARY KEY AUTOINCREMENT,
            id_tamu             TEXT,
            tipe_event          TEXT,
            distance_score      REAL,
            status_verifikasi   TEXT,
            foto_verifikasi_path TEXT,
            timestamp           DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_tamu) REFERENCES tamu(id_tamu)
        )
    ''')

    conn.commit()
    conn.close()
    print(f"[DB] Inisialisasi selesai: {DB_PATH}")


def generate_auto_id_tamu():
    """Generate ID tamu unik berikutnya (T001, T002, ...)."""
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id_tamu FROM tamu")
    rows = c.fetchall()
    conn.close()

    max_num = 0
    for r in rows:
        id_str = r['id_tamu']
        if id_str and id_str.startswith('T') and id_str[1:].isdigit():
            val = int(id_str[1:])
            if val > max_num:
                max_num = val
    return f"T{max_num + 1:03d}"


# Auto-init saat module diimport
init_db()