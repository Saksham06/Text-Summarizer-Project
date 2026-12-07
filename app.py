"""Flask application for the browser demo and JSON API."""

from flask import Flask, jsonify, render_template, request

from textSummarizer import MAX_INPUT_LENGTH, summarize

app = Flask(__name__)
# JSON can encode one Unicode character as a pair of six-byte escapes.
app.config["MAX_CONTENT_LENGTH"] = MAX_INPUT_LENGTH * 12 + 1024


@app.get("/")
def index():
    return render_template("index.html", max_length=MAX_INPUT_LENGTH)


@app.post("/api/summarize")
def summarize_api():
    if not request.is_json:
        return jsonify(error="Send a JSON request body."), 415
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object with a text field."), 400
    try:
        result = summarize(payload.get("text"), payload.get("length", "balanced"))
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(
        summary=result.text,
        sentences=result.sentences,
        input_words=result.input_words,
        summary_words=result.summary_words,
        reduction_percent=result.reduction_percent,
    )


@app.errorhandler(413)
def request_too_large(_error):
    return jsonify(error="The request is too large."), 413


if __name__ == "__main__":
    app.run()
