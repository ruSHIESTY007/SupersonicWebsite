"""Local, same-origin parametric airfoil application."""
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory
from solver_adapter import NoSolution, solve, solve_shape_request

app = Flask(__name__, static_folder='web', static_url_path='/assets')

@app.get('/')
def index():
    return send_from_directory(Path(app.root_path) / 'web', 'index.html')

def run(solver):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Provide a JSON object.'), 400
    try:
        return jsonify(solver(data))
    except NoSolution as error:
        return jsonify(error=str(error), mach_range=error.mach_range), 422
    except ValueError as error:
        return jsonify(error=str(error)), 422

@app.post('/api/solve')
def calculate():
    return run(solve)

@app.post('/api/solve-shape')
def calculate_shape():
    return run(solve_shape_request)

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000)
