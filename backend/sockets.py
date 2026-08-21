from flask_socketio import join_room, leave_room
from flask_jwt_extended import decode_token
from extensions import socketio, db
from models import User, Conversation


def _user_from_auth(auth):
    token = (auth or {}).get("token")
    if not token:
        return None
    try:
        decoded = decode_token(token)
        return db.session.get(User, int(decoded["sub"]))
    except Exception:
        return None


@socketio.on("connect")
def on_connect(auth=None):
    user = _user_from_auth(auth)
    if not user:
        return False
    join_room(f"user_{user.id}")
    return True


@socketio.on("join_conversation")
def join_conversation(data):
    auth = data.get("auth") if isinstance(data, dict) else None
    user = _user_from_auth(auth) if auth else None
    if not user:
        return
    cid = int(data.get("conversation_id"))
    conversation = db.session.get(Conversation, cid)
    if conversation and user.id in (conversation.worker_id, conversation.employer_id):
        join_room(f"conversation_{cid}")


@socketio.on("leave_conversation")
def leave_conversation(data):
    cid = int((data or {}).get("conversation_id", 0) or 0)
    if cid:
        leave_room(f"conversation_{cid}")


@socketio.on("join_job_location")
def join_job_location(data):
    auth = (data or {}).get("auth")
    user = _user_from_auth(auth)
    if not user:
        return
    job_id = int(data.get("job_id"))
    join_room(f"job_{job_id}")
