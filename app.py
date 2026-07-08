"""
Task Manager REST API
A small CRUD service used to demonstrate Flask + Docker containerization.
"""
from flask import Flask, jsonify, request, g
from http import HTTPStatus
import uuid
import logging
import os
import time
import platform

app = Flask(__name__)

@app.before_request
def start_timer():
    g.start_time = time.perf_counter()

@app.after_request
def log_response_time(response):
    elapsed = (time.perf_counter() - g.start_time) * 1000

    logger.info(
        f"{request.method} {request.path} completed in {elapsed:.2f} ms "
        f"Status: {response.status_code}"
    )

    return response

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

# ---- In-memory data store (swap for a real DB later) ----
tasks = {}
request_count = 0

def seed_data():
    for title, done in [("Learn Flask", True), ("Dockerize the app", False)]:
        task_id = str(uuid.uuid4())
        tasks[task_id] = {"id": task_id, "title": title, "done": done}


seed_data()
logger.info("Task Manager API started successfully.")
logger.info(f"Loaded {len(tasks)} sample tasks.")

@app.get("/")
def home():
    return jsonify({
        "message": "Welcome to the Task Manager API",
        "status": "Running",
        "version": "1.0.0"
    }), HTTPStatus.OK

# ---- Health check endpoint (SRE-friendly: used for readiness/liveness probes) ----
@app.get("/health")
def health():

    global request_count
    request_count += 1

    logger.info("Health endpoint accessed.")

    return jsonify({
        "status": "healthy",
        "service": "Task Manager API",
        "version": "1.0.0",
        "tasks": len(tasks)
    }), HTTPStatus.OK

@app.get("/metrics")
def metrics():

    global request_count
    request_count += 1

    return jsonify({

        "service": "Task Manager API",

        "status": "healthy",

        "version": "1.0.0",

        "requests": request_count,

        "tasks": len(tasks),

        "uptime": "Running"

    }), HTTPStatus.OK


# ---- CRUD endpoints ----
@app.get("/api/v1/tasks")
def get_tasks():

    global request_count
    request_count += 1

    start_time = time.perf_counter()

    response = jsonify(list(tasks.values()))

    end_time = time.perf_counter()

    logger.info(
        f"GET /tasks completed in {(end_time - start_time) * 1000:.2f} ms"
    )

    return response, HTTPStatus.OK


@app.get("/api/v1/tasks/<task_id>")
def get_task(task_id):
    task = tasks.get(task_id)
    global request_count
    request_count += 1
    if not task:
        logger.warning(f"Task not found: {task_id}")
        return jsonify({"error": "Task not found"}), HTTPStatus.NOT_FOUND
    return jsonify(task), HTTPStatus.OK


@app.post("/api/v1/tasks")
def create_task():
    data = request.get_json(silent=True) or {}
    title = data.get("title")
    global request_count
    request_count += 1
    if not title:
        return jsonify({"error": "'title' is required"}), HTTPStatus.BAD_REQUEST

    task_id = str(uuid.uuid4())
    task = {"id": task_id, "title": title, "done": bool(data.get("done", False))}
    tasks[task_id] = task
    logger.info(f"Task Created: {task['title']} ({task_id})")
    logger.info(f"Task Updated: {task_id}")
    return jsonify(task), HTTPStatus.CREATED


@app.put("/api/v1/tasks/<task_id>")
def update_task(task_id):
    task = tasks.get(task_id)
    global request_count
    request_count += 1
    if not task:
        logger.warning(f"Task not found: {task_id}")
        return jsonify({"error": "Task not found"}), HTTPStatus.NOT_FOUND

    data = request.get_json(silent=True) or {}
    task["title"] = data.get("title", task["title"])
    task["done"] = data.get("done", task["done"])
    return jsonify(task), HTTPStatus.OK


@app.delete("/api/v1/tasks/<task_id>")
def delete_task(task_id):
    global request_count
    request_count += 1
    if task_id not in tasks:
        logger.warning(f"Task not found: {task_id}")
        return jsonify({"error": "Task not found"}), HTTPStatus.NOT_FOUND
    logger.info(f"Task Deleted: {task_id}")
    del tasks[task_id]
    return "", HTTPStatus.NO_CONTENT


@app.errorhandler(HTTPStatus.NOT_FOUND)
def not_found(e):
    return jsonify({"error": "Resource not found"}), HTTPStatus.NOT_FOUND

@app.errorhandler(Exception)
def handle_exception(error):

    logger.exception(f"Unexpected Error: {error}")

    return jsonify({
        "error": "Internal Server Error",
        "message": "Something went wrong. Please try again later."
    }), HTTPStatus.INTERNAL_SERVER_ERROR

@app.get("/crash")
def crash():
    raise Exception("Simulated application failure")

@app.get("/info")
def info():

    return jsonify({
        "service": "Task Manager API",
        "version": "1.0.0",
        "python_version": platform.python_version(),
        "environment": os.getenv("ENVIRONMENT", "Development"),
        "port": os.getenv("PORT", "5000")
    }), HTTPStatus.OK


if __name__ == "__main__":

    PORT = int(os.getenv("PORT", 5000))

    logger.info(f"Application starting on port {PORT}")

    app.run(
        host="0.0.0.0",
        port=PORT
    )