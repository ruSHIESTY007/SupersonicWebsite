/**
 * Convexity validation for user-drawn airfoils.
 *
 * Reworked from the original geometryValidation.js (Dec 2025). The cross-product
 * approach was right; three bugs kept it from ever accepting a shape:
 *  1. `if (currentSign === 0)` should have been `if (sign === 0)`. currentSign is
 *     always +1 or -1, so `sign` was never set and the first corner always failed.
 *  2. The function never returned true (it fell off the end and returned undefined).
 *  3. A star (pentagram) turns the same way at every corner but goes around twice,
 *     so matching signs alone can't catch a self-crossing outline. Adding up the
 *     turning angles can: a simple convex polygon turns exactly 360° in total.
 *
 * The Python server repeats this check (shape_solver.validate_polygon); this copy
 * exists so the drawing tool can give instant feedback.
 */

/**
 * Finds why a set of vertices is not a valid convex polygon.
 *
 * @param {Array} vertices Polygon corners as [x, y] pairs, in drawing order
 * @param {boolean} closed false while the outline is still being drawn
 * @returns {null | {reason: string, vertex: number|null}} null when valid
 */
export function findConvexityProblem(vertices, closed = true) {
  const n = vertices.length;
  if (n < 3) return closed ? {reason: 'Add at least 3 corners.', vertex: null} : null;

  let sign = 0;
  let totalTurn = 0;
  const corners = closed ? n : n - 2;

  for (let i = 0; i < corners; i++) {
    // Create and save points
    const p1 = vertices[i];
    const p2 = vertices[(i + 1) % n];
    const p3 = vertices[(i + 2) % n];

    // Create vectors
    const vec1x = p2[0] - p1[0], vec1y = p2[1] - p1[1];
    const vec2x = p3[0] - p2[0], vec2y = p3[1] - p2[1];

    // Calculate cross product (turn direction) and dot product (for the turn angle)
    const crossProduct = vec1x * vec2y - vec1y * vec2x;
    const dotProduct = vec1x * vec2x + vec1y * vec2y;

    // Straight-through or repeated corners don't affect convexity
    if (Math.abs(crossProduct) <= 1e-12 * Math.hypot(vec1x, vec1y) * Math.hypot(vec2x, vec2y)) continue;

    const currentSign = crossProduct > 0 ? 1 : -1;
    if (sign === 0) {
      // First time we get a nonzero turn we set the sign
      sign = currentSign;
    } else if (currentSign !== sign) {
      return {reason: `Concave at corner ${(i + 1) % n + 1}. Drag it outward.`, vertex: (i + 1) % n};
    }
    totalTurn += Math.atan2(crossProduct, dotProduct);
  }

  if (closed && sign === 0) return {reason: 'All corners lie on one line.', vertex: null};
  if (closed ? Math.abs(Math.abs(totalTurn) - 2 * Math.PI) > 1e-6 : Math.abs(totalTurn) >= 2 * Math.PI) {
    return {reason: 'The outline crosses itself.', vertex: null};
  }
  return null;
}

/**
 * This function aims to validate whether a provided set of vertices is a convex polygon
 * and thereby valid for analysis.
 *
 * @param {Array} vertices A set of [x, y] vertices describing the airfoil
 * @returns {boolean} Whether the polygon is convex
 */
export function isConvex(vertices) {
  return findConvexityProblem(vertices) === null;
}
