import {createClient, RequestError} from './http.js';
import {approved, land, player} from './navigation.js';

const mounts = new WeakMap();

// Dialogs can change hit testing without changing any intersection rectangle.
// Share only the notification. Each mount owns its timers and exposure history.
const dialogSelector = 'dialog, [role="dialog"], [role="alertdialog"], [aria-modal="true"]';
const subscribers = new Set();
function containsDialog(node) {
    return node.nodeType === 1 && (node.matches(dialogSelector) || node.querySelector(dialogSelector));
}
function affectsDialogs(record) {
    if (record.type === 'attributes') return record.target.matches(dialogSelector);
    return Array.from(record.addedNodes).some(containsDialog) ||
        Array.from(record.removedNodes).some(containsDialog);
}
let dialogs;
function watchDialogs(refresh, signal) {
    if (!subscribers.size) {
        dialogs = new MutationObserver(records => {
            if (records.some(affectsDialogs)) subscribers.forEach(notify => notify());
        });
        dialogs.observe(document.documentElement, {
            subtree: true, childList: true,
            attributeFilter: ['open', 'hidden', 'aria-hidden', 'class', 'style']
        });
    }
    subscribers.add(refresh);
    signal.addEventListener('abort', () => {
        subscribers.delete(refresh);
        if (!subscribers.size) {
            dialogs.disconnect();
            dialogs = undefined;
        }
    }, {once: true});
}

function add(parent, tag, text = '') {
    const node = document.createElement(tag);
    if (tag === 'button') node.type = 'button';
    node.textContent = text;
    parent.append(node);
    return node;
}

export function mountFlow(host, options) {
    const config = {...options};
    const {pageSize, navigation = 'popup'} = config;
    if (pageSize !== undefined && (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > 50))
        throw Error('Page size');
    if (!['popup', 'landing', 'inline'].includes(navigation)) throw Error('Navigation');
    const client = createClient(config);
    mounts.get(host)?.();
    const controller = new AbortController();
    const {signal} = controller;
    const root = add(host, 'section');
    root.className = 'flow';
    const status = add(root, 'p');
    status.setAttribute('role', 'status');
    const grid = add(root, 'div');
    const more = add(root, 'button', 'Load more');
    const panel = add(root, navigation === 'popup' ? 'dialog' : 'section');
    panel.hidden = true;
    const seen = new Set(), shown = options.shown ?? new Set(), cards = new Map(), pending = new Set();
    const size = pageSize ?? 10;
    let busy = false, page = 1, requestId, total, restarted = false, opening, suspended = false;
    let stalledPages = 0, blockedLinks = 0;

    function send(type, context) {
        const {dispatched, done} = client.report({type, ...context});
        pending.add(dispatched);
        dispatched.then(() => pending.delete(dispatched));
        done.then(state => {
            if (!signal.aborted && state === 'unconfirmed') status.textContent = 'Event delivery unconfirmed.';
        });
    }

    // One exposure per game in this mount. 50% for 800 ms is a sample UI policy.
    function visible(node, card) {
        if (!card.ready || !card.intersects || opening || suspended || document.hidden ||
            !node.isConnected) return false;
        if (node.checkVisibility && !node.checkVisibility({opacityProperty: true, visibilityProperty: true}))
            return false;
        const r = node.getBoundingClientRect();
        return node.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
    }
    function schedule(node, card) {
        if (shown.has(card.context.contentId) || !visible(node, card)) {
            clearTimeout(card.timer);
            card.timer = undefined;
            return;
        }
        // An unrelated dialog must not reset a still-visible card's dwell.
        if (card.timer !== undefined) return;
        card.timer = setTimeout(() => {
            card.timer = undefined;
            if (!cards.has(node) || shown.has(card.context.contentId) || !visible(node, card)) return;
            shown.add(card.context.contentId);
            observer.unobserve(node);
            send('show', card.context);
        }, 800);
    }
    const observer = new IntersectionObserver(entries => {
        for (const {target, intersectionRatio} of entries) {
            const card = cards.get(target);
            if (!card) continue;
            card.intersects = intersectionRatio >= 0.5;
            schedule(target, card);
        }
    }, {threshold: [0, 0.5]});
    const refresh = () => cards.forEach((card, node) => schedule(node, card));
    watchDialogs(refresh, signal);
    document.addEventListener('visibilitychange', refresh, {signal});
    window.addEventListener('pagehide', event => {
        if (!event.persisted) return destroy();
        suspended = true;
        refresh();
    }, {signal});
    window.addEventListener('pageshow', () => {
        suspended = false;
        if (navigation === 'landing') opening = undefined;
        refresh();
    }, {signal});

    function close() {
        if (panel.open) panel.close();
        panel.hidden = true;
        panel.replaceChildren();
        opening?.focus({preventScroll: true});
        opening = undefined;
        refresh();
    }
    panel.addEventListener('cancel', event => { event.preventDefault(); close(); }, {signal});
    // The host may call HTMLDialogElement.close() directly. Ignore a queued close after reopening.
    panel.addEventListener('close', () => {
        if (!panel.open && opening) close();
    }, {signal});
    document.addEventListener('securitypolicyviolation', event => {
        if (opening && ['child-src', 'frame-src'].includes(event.effectiveDirective))
            status.textContent = 'Embedding blocked. Try opening in a new tab.';
    }, {signal});

    async function open(node, link, context) {
        if (opening || suspended || document.hidden || !node.isConnected || !cards.has(node)) return;
        opening = node;
        refresh();
        send('click', context);
        try {
            if (navigation === 'landing') return await land(link, config, pending, signal);
            panel.hidden = false;
            if (navigation === 'popup') panel.showModal();
            player(panel, link, close);
            if (navigation === 'inline') panel.scrollIntoView({block: 'nearest'});
        } catch {
            if (signal.aborted) return;
            close();
            status.textContent = 'Could not open this game. Try again.';
        }
    }

    function render(item, index) {
        if (typeof item?.id !== 'string' || !item.id.trim() || item.id.includes(',') || seen.has(item.id)) return;
        if (!approved(item.link, config)) {
            blockedLinks++;
            return;
        }
        seen.add(item.id);
        const context = {contentId: item.id, requestId, position: (page - 1) * size + index + 1};
        const node = add(grid, 'button');
        const card = {context};
        cards.set(node, card);
        node.disabled = true;
        node.onclick = () => open(node, item.link, context);
        const detail = item.detail || {};
        const img = add(node, 'img');
        img.alt = '';
        img.loading = 'lazy';
        img.referrerPolicy = 'no-referrer';
        add(node, 'span', typeof detail.name === 'string' ? detail.name : item.id);
        function ready() {
            if (!cards.has(node)) return;
            node.disabled = false;
            card.ready = true;
            schedule(node, card);
        }
        img.onload = ready;
        img.onerror = () => { img.remove(); ready(); }; // Named text button remains usable.
        observer.observe(node);
        if (approved(detail.banner, config, 'assetOrigins')) img.src = detail.banner;
        else img.onerror();
    }

    function listStatus() {
        if (!seen.size) {
            if (blockedLinks) return 'Game links blocked. Check gameOrigins and link format.';
            return total === 0 ? 'No games available.' : 'No usable games in this response.';
        }
        const loaded = seen.size === 1 ? '1 game loaded' : seen.size + ' games loaded';
        if (!blockedLinks) return loaded;
        const blocked = blockedLinks === 1 ? '1 link blocked.' : blockedLinks + ' links blocked.';
        return loaded + '. ' + blocked;
    }

    function clear() {
        observer.disconnect();
        for (const card of cards.values()) clearTimeout(card.timer);
        cards.clear();
        grid.replaceChildren();
        seen.clear();
        blockedLinks = 0;
    }
    async function load() {
        if (busy || signal.aborted || more.hidden) return;
        busy = true;
        more.disabled = true;
        status.textContent = 'Loading games…';
        try {
            let data;
            try {
                data = await client.page(page, page === 1 ? pageSize : undefined, requestId, signal);
            } catch (e) {
                if (e.message !== 'Session expired' || restarted || signal.aborted) throw e;
                restarted = true;
                page = 1;
                stalledPages = 0;
                requestId = total = undefined;
                clear();
                data = await client.page(1, pageSize, undefined, signal);
            }
            if (signal.aborted) return;
            if (!Array.isArray(data?.items) || data.items.length > size ||
                typeof data.request_id !== 'string' || !data.request_id.trim() ||
                !Number.isSafeInteger(data.total) || data.total < 0 ||
                data.items.length > Math.max(0, data.total - (page - 1) * size) ||
                (page > 1 && (requestId !== data.request_id || data.total > total)))
                throw new RequestError('Invalid page');
            requestId = data.request_id;
            total = data.total;
            const before = seen.size;
            data.items.forEach(render);
            stalledPages = seen.size === before ? stalledPages + 1 : 0;
            more.hidden = data.items.length === 0 || page * size >= total || stalledPages >= 3;
            more.textContent = 'Load more';
            page++;
            status.textContent = listStatus();
        } catch (e) {
            if (signal.aborted) return;
            status.textContent = e instanceof RequestError ? e.message : 'Load failed';
            more.textContent = 'Retry';
        } finally {
            busy = false;
            more.disabled = false;
        }
    }

    function destroy() {
        if (signal.aborted) return;
        controller.abort();
        clear();
        if (panel.open) panel.close();
        root.remove();
        mounts.delete(host);
    }
    more.onclick = load;
    mounts.set(host, destroy);
    void load();
    return destroy;
}
