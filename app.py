"""Local, same-origin parametric airfoil application."""
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from solver_adapter import solve

app = Flask(__name__, static_folder='web', static_url_path='/assets')

@app.get('/')
def index():
    return send_from_directory(Path(app.root_path) / 'web', 'index.html')

@app.post('/api/solve')
def calculate():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Provide a JSON object.'), 400
    try:
        return jsonify(solve(data))
    except (ValueError, RuntimeWarning, FloatingPointError) as error:
        return jsonify(error=str(error)), 422

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
