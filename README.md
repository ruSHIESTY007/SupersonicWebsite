# MachLab — supersonic airfoil analysis

Two modes: **Parametric** (a diamond airfoil from Mach, wedge angle, angle of
attack) and **Interactive** (click out any convex polygon and watch its
shock–expansion solution update live).

Run Online
<https://machlab.onrender.com>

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

CL and CD in both modes are pressure force / (q∞ · chord), per unit span.
They are not dimensional forces. Absolute pressure, force contributions, reference
area normalization, and dimensional lift are not inferred. Detached, nonfinite,
and subsonic-panel cases are rejected. Numerical warnings become visible errors.

Temperature and Mach are linked in the UI by M = V / √(γRT). Changing the
temperature holds the airspeed V and moves the Mach dial; changing Mach keeps the
temperature and sets a new airspeed. The temperature slider stops, with the rest
of its track in red, where Mach would leave the dial's 1.01–10 range. Before that,
amber marks temperatures the slider can reach but where this shape has no attached
solution (usually a detached shock); results are blank there. Both endpoints return
the solvable range as `mach_range`, found by bisecting the solver itself.
The API takes Mach and temperature independently: at a fixed Mach, CL and CD do
not depend on temperature.

### Interactive mode

`shape_solver.py` analyzes a user-drawn polygon using the solver's own
`oblique_shock`, `expansion_fan_M2`, and `nu`. It splits the outline at the
leading edge (most upstream corner) and trailing edge (most downstream corner)
and marches shock/expansion relations along each surface, as `airfoil_pres`
does for the diamond. A drawn diamond reproduces the parametric panel states
to machine precision (see `tests/test_solver.py`).

- Only convex shapes are accepted: on a convex surface every corner after the
  leading edge turns away from the flow, so it is a simple expansion. A concave
  corner would add a shock that interacts with the expansion waves.
- A flat rear face (base) is given freestream pressure; base flow is not modeled.
- Pitch rotates the drawing about x = 0.5 (nose up positive). The reported
  incidence is the angle of the leading-to-trailing-edge chord line.
- CL and CD here are pressure force / (q∞ · chord), chord = |TE − LE|.
  The parametric tab uses the same normalization, so the same diamond gives the
  same coefficients in both tabs.

## Structure

- `app.py`: Flask server, `/api/solve` (parametric) and `/api/solve-shape` (drawn)
- `solver_adapter.py`: input validation, solver mapping, geometry/wave metadata
- `shape_solver.py`: polygon validation and surface march for Interactive mode
- `web/main.js`: tabs and live solving; `controls.js`: Apple-style slider controls
  and the temperature–Mach link;
  `draw.js`: polygon editor; `geometryValidation.js`: instant convexity feedback;
  `visualization.js`, `results.js`, `geometry.js`, `api.js`: shared UI modules
- `tests/`: solver/API verification and optional browser smoke test.

Run verification with `.venv/bin/python -m unittest discover -s tests`.

Optional browser verification (requires the local server running):

```sh
.venv/bin/pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python tests/browser_smoke.py [screenshot_dir]
```

## Potential fixes

- "How to draw" box (Interactive tab)
- Show user errors in proper dialog boxes, with a clear message and how to fix the problem
- Determine how to handle detached show conditions. Perhaps display a notional bow shock but include warning box indicator.