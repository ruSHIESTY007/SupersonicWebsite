async function post(url, body) {
  const response = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Solver request failed.');
  return data;
}
export const solveCase = inputs => post('/api/solve', inputs);
export const solveShape = inputs => post('/api/solve-shape', inputs);
