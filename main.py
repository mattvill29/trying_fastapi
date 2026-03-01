import sqlite3
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List

app = FastAPI()

class NoteBase(BaseModel):
    title: str
    content: str
    pinned: Optional[bool] = False

class NoteCreate(NoteBase):
    pass

class NoteUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    pinned: Optional[bool] = None

class NoteOut(NoteBase):
    id: int
    created_at: str
    updated_at: str

DB_NAME = "notes.db"
TABLE_SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    pinned BOOLEAN DEFAULT FALSE,
    created_at DATETIME,
    updated_at DATETIME
);
"""

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(TABLE_SCHEMA)
    conn.commit()
    conn.close()

init_db()

@app.get("/notes/pinned", response_model=List[NoteOut])
def get_pinned_notes():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE pinned = 1 ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    notes = []
    for row in rows:
        notes.append({
            "id": row[0],
            "title": row[1],
            "content": row[2],
            "pinned": bool(row[3]),
            "created_at": row[4],
            "updated_at": row[5],
        })
    return notes

@app.patch("/notes/{note_id}/pinned", response_model=NoteOut)
def pin_note(note_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Note not found")
    cursor.execute(
        "UPDATE notes SET pinned = 1, updated_at = ? WHERE id = ?",
        (datetime.utcnow().isoformat(), note_id)
    )
    conn.commit()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    updated_row = cursor.fetchone()
    conn.close()
    return {
        "id": updated_row[0],
        "title": updated_row[1],
        "content": updated_row[2],
        "pinned": bool(updated_row[3]),
        "created_at": updated_row[4],
        "updated_at": updated_row[5],
    }

@app.delete("/tasks/{note_id}")
def delete_note(note_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Note not found")
    cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    return {
        "id": row[0],
        "title": row[1],
        "content": row[2],
        "pinned": bool(row[3]),
        "created_at": row[4],
        "updated_at": row[5],
    }

@app.put("/notes/{note_id}", response_model=NoteOut)
def update_note(note_id: int, note: NoteUpdate):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Note not found")
    update_fields = []
    update_values = []
    if note.title is not None:
        update_fields.append("title = ?")
        update_values.append(note.title)
    if note.content is not None:
        update_fields.append("content = ?")
        update_values.append(note.content)
    if note.pinned is not None:
        update_fields.append("pinned = ?")
        update_values.append(note.pinned)
    if update_fields:
        update_fields.append("updated_at = ?")
        update_values.append(datetime.utcnow().isoformat())
        update_values.append(note_id)
        cursor.execute(f"UPDATE notes SET {', '.join(update_fields)} WHERE id = ?", update_values)
        conn.commit()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    updated_row = cursor.fetchone()
    conn.close()
    return {
        "id": updated_row[0],
        "title": updated_row[1],
        "content": updated_row[2],
        "pinned": bool(updated_row[3]),
        "created_at": updated_row[4],
        "updated_at": updated_row[5],
    }

@app.get("/notes/{note_id}", response_model=NoteOut)
def get_note(note_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Note not found")
    return {
        "id": row[0],
        "title": row[1],
        "content": row[2],
        "pinned": bool(row[3]),
        "created_at": row[4],
        "updated_at": row[5],
    }

@app.get("/notes", response_model=List[NoteOut])
def get_all_notes():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    notes = []
    for row in rows:
        notes.append({
            "id": row[0],
            "title": row[1],
            "content": row[2],
            "pinned": bool(row[3]),
            "created_at": row[4],
            "updated_at": row[5],
        })
    return notes

@app.post("/notes", response_model=NoteOut)
def create_note(note: NoteCreate):
    now = datetime.utcnow().isoformat()
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO notes (title, content, pinned, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (note.title, note.content, note.pinned, now, now)
    )
    conn.commit()
    note_id = cursor.lastrowid
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    conn.close()
    return {
        "id": row[0],
        "title": row[1],
        "content": row[2],
        "pinned": bool(row[3]),
        "created_at": row[4],
        "updated_at": row[5],
    }