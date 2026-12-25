import {config} from './settings.js';
import {player, restore} from './navigation.js';

const host = document.querySelector('section');
try {
    const link = restore(config);
    player(host, link, () => {
        if (document.referrer && new URL(document.referrer).origin === location.origin) history.back();
        else location.replace('./index.html');
    });
} catch {
    host.prepend('Selection expired. ');
}
