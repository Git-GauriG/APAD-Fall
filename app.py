from flask import Flask, request, jsonify, make_response
from typing import Optional
from db import get_client, ensure_indexes, find_user_by_userId, create_user, create_session, get_session, delete_session
from security import encrypt, decrypt

app = Flask(__name__)

# Initialize Mongo index on boot
@app.before_first_request
def init_indexes():
    try:
        client = get_client()
        ensure_indexes(client)
        client.close()
    except Exception as e:
        # Don't crash on index creation failure; just log
        print(f"Index init warning: {e}")

@app.route("/health", methods=["GET", "HEAD"])
def health():
    return ("", 200) if request.method == "HEAD" else jsonify({"status": "ok"})

def _bearer_token() -> Optional[str]:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth.split(" ", 1)[1].strip()
    return None


@app.route("/auth/create_user", methods=["POST"])
def create_user_endpoint():
    data = request.get_json(silent=True) or {}
    userId = data.get("userId")
    password = data.get("password")

    if not userId or not password:
        return jsonify({"error": "userId and password are required"}), 400

    client = get_client()
    try:
        existing = find_user_by_userId(client, userId)
        if existing:
            return jsonify({"error": "user_already_exists"}), 409

        encrypted_password = encrypt(password)
        created = create_user(client, userId, encrypted_password)
        if not created:
            # Race condition: someone else created the same userId.
            return jsonify({"error": "user_already_exists"}), 409

        return jsonify({"userId": userId}), 201
    finally:
        client.close()


@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    userId = data.get("userId")
    password = data.get("password")

    if not userId or not password:
        return jsonify({"error": "userId and password are required"}), 400

    client = get_client()
    try:
        user = find_user_by_userId(client, userId)
        if not user:
            return jsonify({"error": "user_not_found"}), 404

        decrypted = decrypt(user.get("password", ""))
        if decrypted != password:
            return jsonify({"error": "wrong_password"}), 401

        token, expires_at = create_session(client, userId)
        payload = {
            "token": token,
            "userId": userId,
            "expiresAt": expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        }
        return jsonify(payload), 200
    finally:
        client.close()

@app.route("/auth/validate", methods=["GET"])
def validate():
    token = _bearer_token()
    if not token:
        return jsonify({"valid": False, "error": "missing_bearer_token"}), 401

    client = get_client()
    try:
        sess = get_session(client, token)
        if not sess:
            return jsonify({"valid": False}), 401
        return jsonify({"valid": True, "userId": sess.get("userId")}), 200
    finally:
        client.close()

@app.route("/auth/logout", methods=["POST"])
def logout():
    token = _bearer_token()
    if not token:
        return jsonify({"error": "missing_bearer_token"}), 401

    client = get_client()
    try:
        deleted = delete_session(client, token)
        status = 204 if deleted else 200  # idempotent: no session means already logged out
        if status == 204:
            resp = make_response("", 204)
        else:
            resp = jsonify({"message": "already_logged_out"})
        return resp
    finally:
        client.close()

if __name__ == "__main__":
    # Default port 8081 to avoid clashing with monolith's 5001
    app.run(host="0.0.0.0", port=8081, debug=False)
