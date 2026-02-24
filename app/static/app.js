let activeDocId = null;

const statusEl = document.getElementById('status');
const tableBody = document.querySelector('#tripleTable tbody');

function setStatus(msg) {
  statusEl.textContent = msg;
}

function renderTriples(triples) {
  tableBody.innerHTML = '';
  triples.forEach((triple) => {
    const row = document.createElement('tr');
    row.innerHTML = `
      <td><input value="${triple.entity ?? ''}" data-field="entity"></td>
      <td><input value="${triple.predicate ?? ''}" data-field="predicate"></td>
      <td><input value="${triple.value ?? ''}" data-field="value"></td>
      <td><input value="${triple.confidence ?? ''}" data-field="confidence"></td>
      <td>${triple.needs_review ? 'yes' : 'no'}</td>
    `;
    tableBody.appendChild(row);
  });
}

function collectTriples() {
  const rows = [...tableBody.querySelectorAll('tr')];
  return rows.map((row) => {
    const read = (field) => row.querySelector(`[data-field="${field}"]`).value;
    const conf = read('confidence');
    return {
      entity: read('entity').trim(),
      predicate: read('predicate').trim(),
      value: read('value').trim(),
      confidence: conf === '' ? null : Number(conf),
      source: 'human',
      needs_review: false,
    };
  });
}

document.getElementById('scrapeBtn').addEventListener('click', async () => {
  const url = document.getElementById('url').value;
  if (!url) {
    setStatus('Enter a URL first.');
    return;
  }

  setStatus('Scraping...');
  const res = await fetch('/api/scrape', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  const data = await res.json();
  if (!res.ok) {
    setStatus(`Scrape failed: ${data.detail || 'unknown error'}`);
    return;
  }

  activeDocId = data.doc_id;
  setStatus(`Scraped doc_id=${data.doc_id}\nPreview: ${data.text_preview}\nTables found: ${data.tables_found}`);
});

document.getElementById('extractBtn').addEventListener('click', async () => {
  if (!activeDocId) {
    setStatus('Scrape a URL first.');
    return;
  }

  setStatus('Running LLM extraction...');
  const res = await fetch(`/api/extract/${activeDocId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: 'gpt-4o-mini' }),
  });
  const data = await res.json();
  if (!res.ok) {
    setStatus(`Extraction failed: ${data.detail || 'unknown error'}`);
    return;
  }

  renderTriples(data.triples);
  setStatus(`Extraction completed. Warnings:\n${(data.warnings || []).join('\n') || 'none'}`);
});

document.getElementById('submitBtn').addEventListener('click', async () => {
  if (!activeDocId) {
    setStatus('No active document to submit.');
    return;
  }

  setStatus('Submitting corrected triples...');
  const res = await fetch(`/api/triples/${activeDocId}/submit`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ triples: collectTriples() }),
  });
  const data = await res.json();
  if (!res.ok) {
    setStatus(`Submit failed: ${data.detail || 'unknown error'}`);
    return;
  }

  renderTriples(data);
  setStatus(`Saved ${data.length} reviewed triples.`);
});