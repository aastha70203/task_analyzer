document.getElementById('analyze-btn').addEventListener('click', async () => {
  const raw = document.getElementById('bulk-json').value;
  const strategy = document.getElementById('strategy').value;
  let tasks;
  try {
    tasks = JSON.parse(raw);
  } catch (e) {
    alert('Invalid JSON');
    return;
  }
  const payload = { strategy, tasks };
  const res = await fetch('/api/tasks/analyze/', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(payload)
  });
  const data = await res.json();
  document.getElementById('output-area').innerText = JSON.stringify(data, null, 2);
});
