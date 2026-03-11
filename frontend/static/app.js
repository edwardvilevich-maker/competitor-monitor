const API_BASE = '';

function showResult(node, html, isError = false) {
  const el = document.getElementById(node);
  if (!el) return;
  el.innerHTML = html;
  el.classList.toggle('error', isError);
}

function showRawJson(data) {
  const el = document.getElementById('rawJson');
  if (!el) return;
  try {
    el.textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
  } catch {
    el.textContent = String(data);
  }
}

function renderTextAnalysis(analysis) {
  if (!analysis) return '';
  const parts = [];
  if (analysis.strengths?.length) {
    parts.push('<p><strong>Сильные стороны:</strong></p><ul>' +
      analysis.strengths.map(s => `<li>${escapeHtml(s)}</li>`).join('') + '</ul>');
  }
  if (analysis.weaknesses?.length) {
    parts.push('<p><strong>Слабые стороны:</strong></p><ul>' +
      analysis.weaknesses.map(w => `<li>${escapeHtml(w)}</li>`).join('') + '</ul>');
  }
  if (analysis.unique_offers?.length) {
    parts.push('<p><strong>Уникальные предложения:</strong></p><ul>' +
      analysis.unique_offers.map(u => `<li>${escapeHtml(u)}</li>`).join('') + '</ul>');
  }
  if (analysis.recommendations?.length) {
    parts.push('<p><strong>Рекомендации:</strong></p><ul>' +
      analysis.recommendations.map(r => `<li>${escapeHtml(r)}</li>`).join('') + '</ul>');
  }
  if (analysis.summary) {
    parts.push('<p><strong>Резюме:</strong> ' + escapeHtml(analysis.summary) + '</p>');
  }
  if (analysis.tariff_score != null) {
    parts.push('<p class="score">Оценка тарифов: ' + analysis.tariff_score + '/10</p>');
  }
  return parts.join('');
}

function renderImageAnalysis(analysis) {
  if (!analysis) return '';
  const parts = [];
  if (analysis.description) {
    parts.push('<p><strong>Описание:</strong> ' + escapeHtml(analysis.description) + '</p>');
  }
  if (analysis.marketing_insights?.length) {
    parts.push('<p><strong>Маркетинговые инсайты:</strong></p><ul>' +
      analysis.marketing_insights.map(i => `<li>${escapeHtml(i)}</li>`).join('') + '</ul>');
  }
  if (analysis.visual_style_analysis) {
    parts.push('<p><strong>Визуальный стиль:</strong> ' + escapeHtml(analysis.visual_style_analysis) + '</p>');
  }
  if (analysis.recommendations?.length) {
    parts.push('<p><strong>Рекомендации:</strong></p><ul>' +
      analysis.recommendations.map(r => `<li>${escapeHtml(r)}</li>`).join('') + '</ul>');
  }
  parts.push('<p class="score">Визуальный стиль: ' + (analysis.visual_style_score ?? '-') + '/10');
  if (analysis.design_score != null) parts.push(' · Дизайн: ' + analysis.design_score + '/10');
  if (analysis.tariff_score != null) parts.push(' · Тариф/позиционирование: ' + analysis.tariff_score + '/10');
  parts.push('</p>');
  return parts.join('');
}

function renderParseDemo(data) {
  if (!data) return '';
  const parts = ['<p><strong>URL:</strong> ' + escapeHtml(data.url) + '</p>'];
  if (data.title) parts.push('<p><strong>Title:</strong> ' + escapeHtml(data.title) + '</p>');
  if (data.h1) parts.push('<p><strong>H1:</strong> ' + escapeHtml(data.h1) + '</p>');
  if (data.first_paragraph) parts.push('<p><strong>Первый абзац:</strong> ' + escapeHtml(data.first_paragraph.slice(0, 300)) + '…</p>');
  if (data.analysis) parts.push(renderTextAnalysis(data.analysis));
  if (data.error) parts.push('<p class="error">' + escapeHtml(data.error) + '</p>');
  return parts.join('');
}

function escapeHtml(s) {
  const div = document.createElement('div');
  div.textContent = s;
  return div.innerHTML;
}

function setLoading(btn, loading) {
  if (btn) {
    btn.disabled = loading;
    btn.textContent = loading ? 'Загрузка…' : btn.dataset.label || btn.textContent;
  }
}

async function analyzeText() {
  const text = document.getElementById('textInput').value.trim();
  if (text.length < 10) {
    showResult('results', '<p class="error">Введите минимум 10 символов.</p>', true);
    return;
  }
  const btn = document.getElementById('analyzeTextBtn');
  btn.dataset.label = 'Проанализировать текст';
  setLoading(btn, true);
  try {
    const res = await fetch(API_BASE + '/analyze_text', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    showRawJson(data);
    if (data.success && data.analysis) {
      showResult('results', renderTextAnalysis(data.analysis), false);
    } else {
      showResult('results', '<p class="error">' + escapeHtml(data.error || data.detail || 'Ошибка') + '</p>', true);
    }
  } catch (e) {
    showResult('results', '<p class="error">Сетевая ошибка: ' + escapeHtml(e.message) + '</p>', true);
    showRawJson({ error: e.message });
  } finally {
    setLoading(btn, false);
  }
}

async function analyzeImage() {
  const input = document.getElementById('imageInput');
  if (!input.files?.length) {
    showResult('results', '<p class="error">Выберите изображение.</p>', true);
    return;
  }
  const btn = document.getElementById('analyzeImageBtn');
  btn.dataset.label = 'Проанализировать изображение';
  setLoading(btn, true);
  const form = new FormData();
  form.append('file', input.files[0]);
  try {
    const res = await fetch(API_BASE + '/analyze_image', {
      method: 'POST',
      body: form,
    });
    const data = await res.json();
    showRawJson(data);
    if (data.success && data.analysis) {
      showResult('results', renderImageAnalysis(data.analysis), false);
    } else {
      showResult('results', '<p class="error">' + escapeHtml(data.error || data.detail || 'Ошибка') + '</p>', true);
    }
  } catch (e) {
    showResult('results', '<p class="error">Сетевая ошибка: ' + escapeHtml(e.message) + '</p>', true);
    showRawJson({ error: e.message });
  } finally {
    setLoading(btn, false);
  }
}

async function parseDemo() {
  let url = document.getElementById('urlInput').value.trim();
  if (!url) {
    showResult('results', '<p class="error">Введите URL.</p>', true);
    return;
  }
  if (!url.startsWith('http://') && !url.startsWith('https://')) url = 'https://' + url;
  const btn = document.getElementById('parseDemoBtn');
  btn.dataset.label = 'Запустить парсинг';
  setLoading(btn, true);
  try {
    const res = await fetch(API_BASE + '/parse_demo', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    showRawJson(data);
    if (data.success && data.data) {
      showResult('results', renderParseDemo(data.data), false);
    } else {
      showResult('results', '<p class="error">' + escapeHtml(data.error || data.detail || 'Ошибка') + '</p>', true);
    }
  } catch (e) {
    showResult('results', '<p class="error">Сетевая ошибка: ' + escapeHtml(e.message) + '</p>', true);
    showRawJson({ error: e.message });
  } finally {
    setLoading(btn, false);
  }
}

async function loadHistory() {
  const btn = document.getElementById('loadHistoryBtn');
  btn.dataset.label = 'Загрузить историю';
  setLoading(btn, true);
  const container = document.getElementById('history');
  try {
    const res = await fetch(API_BASE + '/history');
    const data = await res.json();
    if (data.items?.length) {
      container.innerHTML = data.items.map(item =>
        '<div class="history-item">' +
        '<span class="meta">' + escapeHtml(item.request_type) + ' · ' + (item.timestamp || '').slice(0, 19) + '</span><br>' +
        escapeHtml(item.request_summary || '') + ' → ' + escapeHtml((item.response_summary || '').slice(0, 80)) + '…'
      ).join('');
    } else {
      container.innerHTML = '<p class="muted">История пуста.</p>';
    }
  } catch (e) {
    container.innerHTML = '<p class="error">Ошибка: ' + escapeHtml(e.message) + '</p>';
  } finally {
    setLoading(btn, false);
  }
}

document.getElementById('analyzeTextBtn')?.addEventListener('click', analyzeText);
document.getElementById('analyzeImageBtn')?.addEventListener('click', analyzeImage);
document.getElementById('parseDemoBtn')?.addEventListener('click', parseDemo);
document.getElementById('loadHistoryBtn')?.addEventListener('click', loadHistory);

document.getElementById('imageInput')?.addEventListener('change', function () {
  const preview = document.getElementById('imagePreview');
  preview.innerHTML = '';
  if (this.files?.[0]) {
    const img = document.createElement('img');
    img.src = URL.createObjectURL(this.files[0]);
    preview.appendChild(img);
  }
});
