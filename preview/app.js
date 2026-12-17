let accounts = JSON.parse(localStorage.getItem('mpm_accounts') || '[]');
let selectedId = null;

const PLATFORMS = {
    telegram: { name: 'Telegram', prefix: 'T' },
    whatsapp: { name: 'WhatsApp', prefix: 'W' }
};

function save() {
    localStorage.setItem('mpm_accounts', JSON.stringify(accounts));
}

function renderList() {
    const list = document.getElementById('accountList');
    list.innerHTML = '';

    if (accounts.length === 0) {
        list.innerHTML = `<div style="padding: 12px; text-align: center; color: #64748b; font-size: 12px;">No accounts yet</div>`;
        return;
    }

    accounts.forEach(acc => {
        const item = document.createElement('div');
        item.className = 'account-item' + (acc.id === selectedId ? ' selected' : '');
        item.innerHTML = `
            <span class="dot ${acc.status === 'active' ? 'active' : 'offline'}">●</span>
            <span>${acc.name}</span>
        `;
        item.onclick = () => selectAccount(acc.id);
        list.appendChild(item);
    });
}

function selectAccount(id) {
    const acc = accounts.find(a => a.id === id);
    if (!acc) return;

    selectedId = id;
    acc.status = 'active';
    save();
    renderList();

    document.getElementById('placeholder').classList.add('hidden');
    document.getElementById('tgView').classList.add('hidden');
    document.getElementById('waView').classList.add('hidden');

    if (acc.platform === 'telegram') {
        document.getElementById('tgView').classList.remove('hidden');
        document.getElementById('tgAccountName').textContent = acc.name;
    } else {
        document.getElementById('waView').classList.remove('hidden');
        document.getElementById('waAccountName').textContent = acc.name;
    }
}

function openAddDialog() {
    document.getElementById('addModal').classList.add('show');
    document.getElementById('nameInput').value = '';
    document.getElementById('phoneInput').value = '';
    document.getElementById('platformSelect').value = 'telegram';
}

function closeAddDialog() {
    document.getElementById('addModal').classList.remove('show');
}

function addAccount() {
    let name = document.getElementById('nameInput').value.trim();
    const platform = document.getElementById('platformSelect').value;
    const phone = document.getElementById('phoneInput').value.trim();

    if (!name) {
        alert('Account name required!');
        return;
    }

    const prefix = PLATFORMS[platform].prefix;
    if (!name.toUpperCase().startsWith(prefix)) {
        name = prefix + name;
    }

    accounts.push({
        id: Date.now(),
        name: name,
        platform: platform,
        phone: phone,
        status: 'offline'
    });

    save();
    renderList();
    closeAddDialog();
}

function deleteSelected() {
    if (!selectedId) {
        alert('Select an account first!');
        return;
    }
    if (!confirm('Delete this account?')) return;

    accounts = accounts.filter(a => a.id !== selectedId);
    selectedId = null;
    save();
    renderList();

    document.getElementById('placeholder').classList.remove('hidden');
    document.getElementById('tgView').classList.add('hidden');
    document.getElementById('waView').classList.add('hidden');
}

renderList();
