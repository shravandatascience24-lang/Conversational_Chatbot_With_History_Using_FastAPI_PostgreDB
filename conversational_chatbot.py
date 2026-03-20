import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import requests
import uvicorn
import psycopg2
import json

app = FastAPI()

OLLAMA_API_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "qwen2:0.5b"


# ---------- DATABASE CONNECTION ----------

def get_db_connection():
    print("Creating database connection...")
    return psycopg2.connect(
        host="localhost",
        database="postgres",
        user="postgres",
        password="root"
    )


# ---------- REQUEST MODEL ----------

class ChatRequest(BaseModel):
    user_id: int | None = None
    session_id: str | None = None
    message: str


# ---------- CREATE NEW CONVERSATION ----------

def create_conversation():
    print("Inside Create conversation...")
    conn = get_db_connection()
    cur = conn.cursor()

    print("Creating new conversation history...")
    
    cur.execute(
        '''
        INSERT INTO "Conversation_History"(history)
        VALUES ('[]')
        RETURNING user_id
        '''
    )

    #user_id = cur.fetchone()[0]
    #id = cur.fetchone()[1]
    user_id = cur.fetchone()[0]
    print(f"New conversation created with user_id: {user_id}")

    print("Inserting into session management table...")
    session_id =str(create_session_id())
    print(f"Session ID length: {session_id.__len__()}")

    cur.execute(
        '''
        INSERT INTO "Session_Management"(user_id, session_id, history)
        VALUES (%s, %s, %s)
        RETURNING user_id,session_id
        ''',
        (user_id, session_id, '[]')
    )


    conn.commit()
    cur.close()
    conn.close()

    return user_id, session_id

#----------- CREATE NEW SESSION ID ----------
def create_session_id():
    session_id = uuid.uuid4()
    print(f"New session created with session_id: {session_id}")
    return session_id

def create_new_session(user_id):
    conn = get_db_connection()
    cur = conn.cursor()

    print("Creating new session for the existing user_id...")
    
    session_id = str(create_session_id())

    cur.execute(
        '''
        INSERT INTO "Session_Management"(user_id, session_id, history)
        VALUES (%s, %s, %s)
        RETURNING user_id,session_id
        ''',
        (user_id, session_id, '[]')
    )

    conn.commit()
    cur.close()
    conn.close()

    return session_id

# ---------- GET CONVERSATION HISTORY ----------

def get_conversation(user_id,session_id):

    print("Fetching conversation history...")
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        '''
        SELECT history
        FROM "Session_Management"
        WHERE user_id = %s and session_id = %s
        ''',
        (user_id, session_id)
    )

    row = cur.fetchone()

    cur.close()
    conn.close()

    if row:
        return row[0]

    return []


# ---------- UPDATE CONVERSATION ----------

def update_conversation(user_id,session_id, history):

    conn = get_db_connection()
    cur = conn.cursor()
    print("Updating conversation...")
    
    try:
        cur.execute(
            '''
            UPDATE "Conversation_History"
            SET history = %s
            WHERE user_id = %s 
            ''',
            (json.dumps(history), user_id)
        )


        cur.execute(
            '''
            UPDATE "Session_Management"
            SET history = %s
            WHERE user_id = %s and session_id = %s
            ''',
            (json.dumps(history), user_id, session_id)
        )
    except Exception as e:
        print(f"Error updating conversation: {e}")
    conn.commit()
    cur.close()
    conn.close()


# ---------- CHAT ENDPOINT ----------

@app.post("/chat")
def chat(request: ChatRequest):
    history = []
    # Create conversation if user_id or  doesn't exist
    if request.user_id is None or request.user_id == 0:
        print("No user_id provided. Checking for session ID...")
        if request.session_id.__len__() > 0:
            print("Session ID provided for new conversation. Raising error...")
            raise HTTPException(status_code=400, detail="Session ID should not be provided for new conversations.")
        print("No session ID provided. Creating new user and session...")
        user_id, session_id = create_conversation()
       
    elif request.user_id is not None and (request.session_id is None or request.session_id.__len__() == 0):
        #raise HTTPException(status_code=400, detail="Session ID is required for existing conversations.")
        print("Session ID is required for existing conversations.")
        user_id = request.user_id
        session_id = create_new_session(user_id)
    else:
        user_id = request.user_id
        session_id = request.session_id
        history = get_conversation(user_id,session_id)

    # Add user message
    history.append({
        "role": "user",
        "content": request.message
    })

    # Limit context size
    history = history[-20:]

    payload = {
        "model": OLLAMA_MODEL,
        "messages": history,
        "stream": False
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload)
        response.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    data = response.json()

    assistant_reply = data["message"]["content"]

    # Add assistant response
    history.append({
        "role": "assistant",
        "content": assistant_reply
    })

    update_conversation(user_id,session_id, history)

    return {
        "user_id": user_id,
        "session_id": session_id,
        "response": assistant_reply
    }


# ---------- RUN SERVER ----------

if __name__ == "__main__":
    uvicorn.run("conversational_chatbot:app", host="127.0.0.1", port=8000, reload=True)



