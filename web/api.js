export async function solveCase(inputs) {
  const response = await fetch('/api/solve', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(inputs)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Solver request failed.');
  return data;
}
