import sqlite3, json
from datetime import datetime
def conn(path):
    c=sqlite3.connect(path, check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c
def init_db(path):
    with conn(path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS requests(
        id TEXT PRIMARY KEY, requester TEXT, description TEXT, area TEXT, classification TEXT,
        confidence INTEGER, rationale TEXT, missing_info TEXT, questions TEXT, next_action TEXT,
        status TEXT DEFAULT 'Open', extra_context TEXT DEFAULT '', created_at TEXT)""")
        c.execute("""CREATE TABLE IF NOT EXISTS events(
        id INTEGER PRIMARY KEY AUTOINCREMENT, request_id TEXT, event_type TEXT, details TEXT, created_at TEXT)""")
def save_request(path, rid, requester, desc, area, result):
    with conn(path) as c:
        c.execute("""INSERT INTO requests(id,requester,description,area,classification,confidence,rationale,
        missing_info,questions,next_action,status,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        (rid,requester,desc,area,result["classification"],result["confidence"],result["rationale"],
         json.dumps(result["missing_info"]),json.dumps(result["questions"]),result["next_action"],"Open",datetime.now().isoformat(timespec="seconds")))
    add_event(path,rid,"Request created",f"Initial classification: {result['classification']}")
def list_requests(path):
    with conn(path) as c:
        return [dict(x) for x in c.execute("SELECT * FROM requests ORDER BY created_at DESC")]
def get_request(path,rid):
    with conn(path) as c:
        x=c.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
        return dict(x) if x else None
def update_status(path,rid,status):
    update_request_fields(path,rid,{"status":status})
def update_request_fields(path,rid,fields):
    if not fields:return
    cols=", ".join(f"{k}=?" for k in fields)
    with conn(path) as c:c.execute(f"UPDATE requests SET {cols} WHERE id=?",(*fields.values(),rid))
def add_event(path,rid,event_type,details):
    with conn(path) as c:
        c.execute("INSERT INTO events(request_id,event_type,details,created_at) VALUES(?,?,?,?)",
        (rid,event_type,details,datetime.now().isoformat(timespec="seconds")))
def get_events(path,rid):
    with conn(path) as c:
        return [dict(x) for x in c.execute("SELECT * FROM events WHERE request_id=? ORDER BY id DESC",(rid,))]
