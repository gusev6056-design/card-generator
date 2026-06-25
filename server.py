import os
from flask import Flask, request, send_file
from card_generator_html import generate_profile_card

app = Flask(__name__)

@app.route("/profile", methods=["POST"])
def profile():
    data = request.get_json(force=True)
    buf = generate_profile_card(**data)
    buf.seek(0)
    return send_file(buf, mimetype="image/png")

@app.route("/health")
def health():
    return "ok"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))