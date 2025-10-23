# utility/agent.py
import sqlite3
import pandas as pd
import os
import re
from typing import List, Optional, Tuple, Dict, Any
from dotenv import load_dotenv
import ollama

load_dotenv()

# LLM Client setup - Ollama (local LLM)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # Default to Ollama



def setup_database(csv_folder: str = "data") -> sqlite3.Connection:

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    
    # Define expected CSV files and their table names
    csv_files = {
        "departemen.csv": "Departemen",
        "karyawan.csv": "Karyawan", 
        "review_kinerja.csv": "Review_Kinerja"
    }
    
    for csv_file, table_name in csv_files.items():
        csv_path = os.path.join(csv_folder, csv_file)
        
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV file not found: {csv_path}")
            
        # Load CSV into DataFrame
        df = pd.read_csv(csv_path)
        
        # Load into SQLite
        df.to_sql(table_name, conn, if_exists="replace", index=False)
        print(f"Loaded {len(df)} rows from {csv_file} into {table_name}")
    
    return conn

def get_departments(conn: sqlite3.Connection) -> List[str]:
    """Get list of department names from database."""
    try:
        rows = conn.execute("SELECT nama_departemen FROM Departemen").fetchall()
        return [row[0] for row in rows if row[0] is not None]
    except sqlite3.Error as e:
        print(f"Error fetching departments: {e}")
        return []

# -------------------------
# LLM Integration
# -------------------------

def call_llm(prompt: str, model: str = "llama2") -> str:
    ollama_model = "llama3.2:latest"
    
    system_prompt = "Anda adalah asisten yang membantu menganalisis data kualitatif. Berikan jawaban yang jelas dan terstruktur dalam bahasa Indonesia."
    
    try:
        
        response = ollama.generate(model=ollama_model, prompt=f"{system_prompt}\n\n{prompt}")
        
        return response.response
    except Exception as e:
        return f"[Ollama Error: {e}]"

# -------------------------
# Agent Planning
# ------------------------- 

def agent_plan(question: str, departments: List[str]) -> Tuple[str, Optional[str]]:
    
    q_lower = question.lower().strip()
    
    # Detect if question needs qualitative analysis
    qualitative_cues = [
        "masalah", "tema", "keluhan", "tantangan", "kendala", "wawasan", 
        "kesimpulan", "mengapa", "kenapa", "ringkas", "ringkasan", 
        "summary", "opini", "sentimen", "analisis", "evaluasi"
    ]
    
    needs_comments = any(cue in q_lower for cue in qualitative_cues)
    
    # Detect department mentioned in question
    detected_dept = None
    for dept in sorted(departments, key=len, reverse=True):
        pattern = r"\b" + re.escape(dept.lower()) + r"\b"
        if re.search(pattern, q_lower):
            detected_dept = dept
            break
    
    # Special case: if question mentions comments/feedback
    if ("komentar" in q_lower or "feedback" in q_lower) and detected_dept:
        needs_comments = True
    
    if needs_comments and detected_dept:
        plan = f"Pertanyaan memerlukan analisis kualitatif. Akan mengambil komentar_manajer untuk departemen '{detected_dept}'."
        return plan, detected_dept
    
    if needs_comments and not detected_dept:
        plan = "Pertanyaan memerlukan analisis kualitatif, tetapi departemen tidak terdeteksi."
        return plan, None
    
    plan = "Pertanyaan tampak terstruktur. Untuk template ini, fokus pada komentar. Sebutkan departemen agar dapat mengambil komentar."
    return plan, None

# -------------------------
# SQL Generation and Execution
# -------------------------

def build_comments_sql(department_name: str) -> str:
    """Build SQL query to get manager comments for a department."""
    # Escape single quotes in department name
    safe_dept = department_name.replace("'", "''")
    
    return f"""
    SELECT R.komentar_manajer 
    FROM Review_Kinerja R 
    JOIN Karyawan K ON R.karyawan_id = K.karyawan_id 
    JOIN Departemen D ON K.departemen_id = D.departemen_id 
    WHERE D.nama_departemen = '{safe_dept}'
    """

def execute_sql(conn: sqlite3.Connection, sql: str) -> List[str]:
    """Execute SQL query and return list of comments."""
    try:
        rows = conn.execute(sql).fetchall()
        comments = []
        for row in rows:
            comment = row[0]
            if isinstance(comment, str) and comment.strip():
                comments.append(comment.strip())
        return comments
    except sqlite3.Error as e:
        print(f"SQL execution error: {e}")
        return []

# -------------------------
# RAG Processing
# -------------------------

def process_rag(comments: List[str], question: str) -> str:
    if not comments:
        return "Tidak ada komentar yang ditemukan untuk dianalisis."
    
    # Prepare context for LLM
    comments_text = "\n".join([f"- {comment}" for comment in comments])
    
    prompt = f"""
    Berdasarkan komentar review kinerja berikut:

    {comments_text}

    Pertanyaan: {question}

    Analisis dan berikan ringkasan yang mencakup:
    1. Tema utama yang muncul dari komentar
    2. Masalah atau tantangan yang diidentifikasi
    3. Kesimpulan dan rekomendasi singkat

    Berikan jawaban dalam bahasa Indonesia yang jelas dan terstruktur.
    """
    
    return call_llm(prompt)

# -------------------------
# Main Agent Function
# -------------------------

def run_agent(question: str, csv_folder: str = "data") -> str:
    print(f"Processing question: {question}")
    
    conn = setup_database(csv_folder)
    departments = get_departments(conn)
    
    plan, detected_dept = agent_plan(question, departments)
    print(f"Plan: {plan}")
    
    if not detected_dept:
        return f"Tidak dapat memproses pertanyaan. {plan}\nDepartemen yang tersedia: {', '.join(departments)}"
    
    # Step 3: SQL execution
    print(f"Executing SQL for department: {detected_dept}")
    sql = build_comments_sql(detected_dept)
    print(f"SQL: {sql}")
    
    comments = execute_sql(conn, sql)
    print(f"Retrieved {len(comments)} comments")
    
    # Step 4: RAG processing
    print("Processing with RAG...")
    result = process_rag(comments, question)
    
    # Close database connection
    conn.close()
    
    return result

