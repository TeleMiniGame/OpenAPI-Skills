import {config} from './settings.js';
import {mountFlow} from './flow.js';

const host = document.querySelector('#games');
const picker = document.querySelector('select');
const shown = new Set(); // Same placement and visit when only the navigation style changes.
document.querySelector('small').textContent = config.mode === 'mock' ?
    'MiniGame  /  Local demo' : 'MiniGame  /  ' + config.environment;
function start() {
    try { mountFlow(host, {...config, navigation: picker.value, shown}); }
    catch { host.textContent = 'Check configuration, HTTPS and browser support.'; }
}
picker.onchange = start;
start();
