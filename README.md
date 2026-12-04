# MachLab — parametric supersonic airfoil analysis

Run locally:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

Open http://127.0.0.1:5000. The frontend and API share one origin.

## Deploy

`app.run()` is Flask's development server and is for local use only. In
production the app runs under gunicorn, binding to the port the host provides:

```sh
gunicorn app:app --bind 0.0.0.0:$PORT
```

`render.yaml` configures this for Render (New → Blueprint → select this repo).
`.python-version` pins Python 3.12. No database, secrets, or build step needed.

## Physics and conventions

`supersonicSolver.py` is the authoritative aerodynamic solver. Its optional
`include_states` return exposes existing internal panel states without changing
legacy return values. Compatibility changes replace `np.atan` with `np.arctan`.
The negative-incidence expansion branch is corrected to mirror positive incidence.

The API's `included_angle` is passed straight to the solver's `included_angle`
(`theta` inside `airfoil_pres`): it is the full included angle, not the
individual panel inclination, which is `included_angle / 2`. A/B/C/D are
leading/upper midpoint/trailing/lower midpoint. Coordinates have unit chord,
x downstream, y upward. Geometry rotates by −alpha; surface angles match the
solver's flow-turning expressions. The diamond has equal front/rear chord lengths.

Pressure is p/p∞, and Cp and Mach are piecewise uniform on each panel. Probing
selects the nearest surface within a finite screen distance, not a CFD field.
Expansion fan bounding rays use incoming and outgoing Mach angles plus their
respective flow directions. Intermediate rays illustrate fan extent only; no
intermediate pressure states are claimed. Trailing-edge waves are omitted because
legacy wave-array entries copy leading-edge values rather than solve exit physics.

CL and CD preserve the original pressure-force methodology and normalization.
They are not dimensional forces. Absolute pressure, force contributions, reference
area normalization, and dimensional lift are not inferred. Detached, nonfinite,
and subsonic-panel cases are rejected. Numerical warnings become visible errors.

## Structure

- `app.py`: local Flask server and `/api/solve`
- `solver_adapter.py`: input validation, solver mapping, geometry/wave metadata
- `web/controls.js`, `api.js`, `geometry.js`, `visualization.js`, `results.js`: UI modules
- `tests/`: solver/API verification and optional browser smoke test.

Run verification with `.venv/bin/python -m unittest discover -s tests`.

Optional browser verification (requires the local server running):

```sh
.venv/bin/pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_smoke.py
```
