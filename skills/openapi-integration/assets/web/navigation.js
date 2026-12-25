export function approved(value, config, field = 'gameOrigins') {
    if (typeof value !== 'string' || /[\s\\\x00-\x1f]/.test(value)) return false;
    try {
        const url = new URL(value);
        if (url.username || url.password) return false;
        if (config.mode === 'mock') return url.origin === location.origin && /^https?:$/.test(url.protocol);
        return config.mode === 'direct' && url.protocol === 'https:' &&
            Array.isArray(config[field]) && config[field].includes(url.origin);
    } catch { return false; }
}

// Preserve custom routes, query order and attribution fragments.
export function player(parent, link, close) {
    const back = document.createElement('button');
    back.type = 'button';
    back.textContent = 'Back to games';
    back.onclick = close;
    const external = document.createElement('a');
    external.href = link;
    external.rel = 'noopener noreferrer';
    external.target = '_blank';
    external.textContent = 'Open in new tab';
    const frame = document.createElement('iframe');
    frame.title = 'Selected game';
    frame.allow = 'fullscreen; autoplay; gamepad';
    frame.referrerPolicy = 'strict-origin-when-cross-origin';
    frame.src = link;
    parent.replaceChildren(back, external, frame);
    back.focus();
}

function scope(config) {
    return JSON.stringify([config.mode, config.environment, config.clientId, config.siteId,
        config.slotId, config.userId]);
}

export async function land(link, config, pending, signal) {
    const destination = new URL('./player.html', import.meta.url);
    if (destination.origin !== location.origin) throw Error('Landing origin');
    const ticket = crypto.randomUUID();
    destination.hash = ticket;
    const key = 'flow.launch.' + ticket;
    sessionStorage.setItem(key, JSON.stringify({link, scope: scope(config), until: Date.now() + 60000}));
    try {
        await Promise.race([Promise.all(pending), new Promise(resolve => setTimeout(resolve, 200))]);
        if (!signal.aborted) {
            location.assign(destination.href);
            return;
        }
    } catch { /* Remove the ticket if navigation is unavailable. */ }
    sessionStorage.removeItem(key);
    throw Error('Navigation failed');
}

export function restore(config) {
    const ticket = location.hash.slice(1);
    if (!/^[0-9a-f-]{36}$/.test(ticket)) throw Error('Missing selection');
    const key = 'flow.launch.' + ticket;
    const selection = JSON.parse(sessionStorage.getItem(key));
    sessionStorage.removeItem(key);
    history.replaceState(null, '', location.pathname);
    if (!selection || selection.scope !== scope(config) || !Number.isSafeInteger(selection.until) ||
        selection.until <= Date.now() || !approved(selection.link, config)) throw Error('Invalid selection');
    return selection.link;
}
