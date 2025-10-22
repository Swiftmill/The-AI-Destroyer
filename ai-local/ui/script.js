const API_BASE = 'http://localhost:8000';

const chatWindow = document.getElementById('chat-window');
const chatForm = document.getElementById('chat-form');
const chatInput = document.getElementById('chat-input');
const allowWebToggle = document.getElementById('allow-web');
const learnButton = document.getElementById('learn-button');

let lastUserMessage = '';

function addMessage(role, text, sources = []) {
  const bubble = document.createElement('div');
  bubble.className = `bubble ${role}`;
  bubble.innerText = text;
  if (sources && sources.length) {
    const sourceList = document.createElement('div');
    sourceList.className = 'sources';
    sources.forEach((url) => {
      const link = document.createElement('a');
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = url;
      sourceList.appendChild(link);
    });
    bubble.appendChild(sourceList);
  }
  chatWindow.appendChild(bubble);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function sendMessage(message, allowWeb) {
  addMessage('user', message);
  const payload = { message, allow_web: allowWeb };
  try {
    const response = await fetch(`${API_BASE}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error('Erreur API');
    }
    const data = await response.json();
    addMessage('assistant', data.answer, data.sources);
    const wantsLearning = data.answer.toLowerCase().includes('veux-tu que je cherche');
    learnButton.classList.toggle('hidden', !wantsLearning);
    return data;
  } catch (error) {
    addMessage('assistant', `Erreur: ${error.message}`);
    console.error(error);
  }
}

chatForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;
  lastUserMessage = message;
  const allowWeb = allowWebToggle.checked;
  chatInput.value = '';
  await sendMessage(message, allowWeb);
});

learnButton.addEventListener('click', async () => {
  if (!lastUserMessage) return;
  await sendMessage(lastUserMessage, true);
});

// Tabs
const tabButtons = document.querySelectorAll('.tab-buttons button');
const tabContents = document.querySelectorAll('.tab-content');

tabButtons.forEach((button) => {
  button.addEventListener('click', () => {
    tabButtons.forEach((btn) => btn.classList.remove('active'));
    tabContents.forEach((content) => content.classList.remove('active'));
    button.classList.add('active');
    const target = document.getElementById(button.dataset.target);
    if (target) target.classList.add('active');
  });
});

// Rules
const rulesList = document.getElementById('rules-list');
const ruleForm = document.getElementById('rule-form');

async function loadRules() {
  const response = await fetch(`${API_BASE}/rules`);
  if (!response.ok) return;
  const data = await response.json();
  rulesList.innerHTML = '';
  data.forEach((rule) => {
    const item = document.createElement('li');
    item.textContent = `${rule.if_text} → ${rule.reply_text}`;
    rulesList.appendChild(item);
  });
}

ruleForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const ifText = document.getElementById('rule-if').value.trim();
  const replyText = document.getElementById('rule-reply').value.trim();
  if (!ifText || !replyText) return;
  const response = await fetch(`${API_BASE}/rules`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ if_text: ifText, reply_text: replyText }),
  });
  if (response.ok) {
    document.getElementById('rule-if').value = '';
    document.getElementById('rule-reply').value = '';
    loadRules();
  }
});

// Aliases
const aliasList = document.getElementById('alias-list');
const aliasForm = document.getElementById('alias-form');

async function loadAliases() {
  const response = await fetch(`${API_BASE}/aliases`);
  if (!response.ok) return;
  const data = await response.json();
  aliasList.innerHTML = '';
  Object.entries(data).forEach(([alias, canonical]) => {
    const item = document.createElement('li');
    item.textContent = `${alias} → ${canonical}`;
    aliasList.appendChild(item);
  });
}

aliasForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const aliasKey = document.getElementById('alias-key').value.trim();
  const aliasValue = document.getElementById('alias-value').value.trim();
  if (!aliasKey || !aliasValue) return;
  const response = await fetch(`${API_BASE}/aliases`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ alias: aliasKey, canonical: aliasValue }),
  });
  if (response.ok) {
    document.getElementById('alias-key').value = '';
    document.getElementById('alias-value').value = '';
    loadAliases();
  }
});

// Facts
const factsContainer = document.getElementById('facts-container');
const factFilter = document.getElementById('fact-filter');
const refreshFacts = document.getElementById('refresh-facts');

async function loadFacts() {
  const filter = factFilter.value.trim();
  const url = filter ? `${API_BASE}/facts?topic=${encodeURIComponent(filter)}` : `${API_BASE}/facts`;
  const response = await fetch(url);
  if (!response.ok) return;
  const data = await response.json();
  factsContainer.innerHTML = '';
  data.forEach((fact) => {
    const card = document.createElement('div');
    card.className = 'fact-card';
    const title = document.createElement('h3');
    title.textContent = fact.topic || 'Sujet';
    const summary = document.createElement('p');
    summary.textContent = fact.summary;
    const sourceBox = document.createElement('div');
    sourceBox.className = 'sources';
    (fact.sources || []).forEach((url) => {
      const link = document.createElement('a');
      link.href = url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = url;
      sourceBox.appendChild(link);
    });
    card.appendChild(title);
    card.appendChild(summary);
    card.appendChild(sourceBox);
    factsContainer.appendChild(card);
  });
}

refreshFacts.addEventListener('click', () => loadFacts());
factFilter.addEventListener('keyup', (event) => {
  if (event.key === 'Enter') loadFacts();
});

// Memory
const memoryNotes = document.getElementById('memory-notes');
const memoryPreferences = document.getElementById('memory-preferences');
const memoryStatus = document.getElementById('memory-status');
const saveMemory = document.getElementById('save-memory');

async function loadMemory() {
  const response = await fetch(`${API_BASE}/memory`);
  if (!response.ok) return;
  const data = await response.json();
  memoryNotes.value = (data.notes || []).join('\n');
  memoryPreferences.value = JSON.stringify(data.preferences || {}, null, 2);
}

saveMemory.addEventListener('click', async () => {
  let preferences = {};
  try {
    preferences = memoryPreferences.value.trim() ? JSON.parse(memoryPreferences.value) : {};
  } catch (error) {
    memoryStatus.textContent = 'JSON invalide pour les préférences.';
    memoryStatus.className = 'memory-status error';
    return;
  }
  const notes = memoryNotes.value.split('\n').filter((line) => line.trim().length);
  const response = await fetch(`${API_BASE}/memory`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ notes, preferences }),
  });
  if (response.ok) {
    memoryStatus.textContent = 'Mémoire sauvegardée.';
    memoryStatus.className = 'memory-status success';
  } else {
    memoryStatus.textContent = "Échec de la sauvegarde.";
    memoryStatus.className = 'memory-status error';
  }
});

// Initial load
loadRules();
loadAliases();
loadFacts();
loadMemory();
