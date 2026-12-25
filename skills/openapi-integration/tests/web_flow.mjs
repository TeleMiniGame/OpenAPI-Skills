// Real dialog state, browser hit tests and signed requests to the loopback receiver.
import {setTimeout as delay} from 'node:timers/promises';

export async function checkFlow({page, site, log, begin, pass, check, until, setSlotFault}) {
    const card = '.flow > div button:enabled';
    const events = () => log.filter(r => r.method === 'POST');
    const shows = () => events().filter(r => r.event === 'show');
    const owners = () => shows().map(r => r.fields.user_id).sort().join();
    const notice = page.locator('#notice');
    const status = page.locator('[role=status]');
    const hit = id => page.locator('#' + id + ' ' + card).evaluate(node => {
        const r = node.getBoundingClientRect();
        return !document.hidden && r.top >= 0 && r.bottom <= innerHeight &&
            node.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2));
    });
    async function mount({two = false, covered = false, pageSize = 1, expected = two ? 2 : 1} = {}) {
        await page.goto(site + '/mock-game.html');
        log.length = 0;
        await page.evaluate(async ({two, covered, pageSize}) => {
            const {mountFlow} = await import('./flow.js');
            const {config} = await import('./settings.js');
            const main = document.querySelector('main');
            main.innerHTML = '<div id="a"></div><div id="b"></div><dialog id="notice">Notice</dialog>';
            Object.assign(main.style, {display: 'flex', gap: '30px', minHeight: '220vh'});
            if (covered) document.querySelector('#notice').showModal();
            window.disposeFlow = {};
            for (const id of two ? ['a', 'b'] : ['a']) {
                const host = document.getElementById(id);
                host.style.width = '260px';
                window.disposeFlow[id] = mountFlow(host, {...config, userId: id, pageSize});
            }
        }, {two, covered, pageSize});
        await page.waitForFunction(({card, expected}) => {
            const states = [...document.querySelectorAll('[role=status]')];
            return states.length && states.every(s => s.textContent && !s.textContent.startsWith('Loading')) &&
                document.querySelectorAll(card).length === expected;
        }, {card, expected});
    }

    begin('host modal closed without a geometry change, full dwell and no repeat after scrolling');
    await mount({covered: true});
    await delay(1000);
    check(!await hit('a') && !events().length);
    await notice.evaluate(d => d.close());
    check(await hit('a'));
    await delay(400);
    check(!events().length);
    await until(() => shows().length === 1);
    await page.evaluate(() => scrollTo(0, innerHeight));
    await page.waitForFunction(s => document.querySelector(s).getBoundingClientRect().bottom < 0, card);
    await page.evaluate(() => scrollTo(0, 0));
    await notice.evaluate(d => d.showModal());
    await page.keyboard.press('Escape');
    await notice.waitFor({state: 'hidden'});
    await delay(1000);
    check(await hit('a') && owners() === 'a' && events().length === 1);
    pass();

    begin('closing the first game dialog restores both placements exactly once');
    await mount({two: true});
    await page.locator('#a ' + card).click();
    await page.frameLocator('iframe').getByText('Game frame loaded').waitFor();
    await delay(1000);
    check(!await hit('b') && events().length === 1 && events()[0].event === 'click' &&
        events()[0].fields.user_id === 'a');
    await page.keyboard.press('Escape');
    await page.locator('iframe').waitFor({state: 'detached'});
    check(await hit('a') && await hit('b'));
    await until(() => shows().length === 2);
    await delay(950);
    check(owners() === 'a,b' && events().length === 3 &&
        new Set(shows().map(r => r.fields.session_id)).size === 2 &&
        shows().every(r => r.code === 200 && r.fields.content_ids === 'game-1' && r.fields.position === '1') &&
        shows().find(r => r.fields.user_id === 'a').fields.session_id === events()[0].fields.session_id);
    pass();

    begin('native close releases the player and restores both exposure timers');
    await mount({two: true});
    await page.locator('#a ' + card).click();
    await page.frameLocator('iframe').getByText('Game frame loaded').waitFor();
    await page.locator('#a dialog').evaluate(d => d.close());
    await page.locator('iframe').waitFor({state: 'detached'});
    await until(() => shows().length === 2);
    check(owners() === 'a,b' && events().length === 3 && await hit('a') && await hit('b'));
    pass();

    begin('brief occlusion cancels pending time and requires a new continuous dwell');
    await mount();
    check(await hit('a'));
    await delay(400);
    await notice.evaluate(d => d.showModal());
    check(!await hit('a'));
    await delay(170);
    await notice.evaluate(d => d.close());
    await delay(490);
    check(await hit('a') && !events().length);
    await until(() => shows().length === 1);
    check(owners() === 'a');
    pass();

    begin('removing a host dialog resumes the surviving mount only');
    await mount({two: true, covered: true});
    await delay(950);
    check(!events().length);
    await page.evaluate(() => {
        window.disposeFlow.a();
        document.querySelector('#notice').remove();
    });
    await until(() => shows().length === 1);
    await delay(950);
    check(owners() === 'b' && await hit('b') && !await page.locator('#a .flow').count());
    pass();

    begin('a nonmodal dialog blocks only the covered card');
    await mount({two: true});
    await notice.evaluate(d => {
        const r = document.querySelector('#a .flow > div button').getBoundingClientRect();
        Object.assign(d.style, {position: 'fixed', margin: '0', left: r.left + 'px', top: r.top + 'px',
            width: r.width + 'px', height: r.height + 'px', zIndex: '20'});
        d.show();
    });
    check(!await hit('a') && await hit('b'));
    await delay(1100);
    check(owners() === 'b');
    await notice.evaluate(d => d.close());
    await until(() => shows().length === 2);
    check(owners() === 'a,b');
    pass();

    const changePage = change => setSlotFault((_res, body, end) => {
        const reply = JSON.parse(body);
        change(reply.data);
        end(JSON.stringify(reply));
    });
    begin('empty inventory and a rejected game destination have distinct safe states');
    changePage(data => Object.assign(data, {items: [], total: 0}));
    await mount({expected: 0});
    check(await status.innerText() === 'No games available.' && !events().length);
    changePage(data => {
        data.total = 1;
        data.items[0].link = 'https://other.invalid/play?private=fixture';
    });
    await mount({expected: 0});
    await delay(950);
    check(await status.innerText() === 'Game links blocked. Check gameOrigins and link format.' &&
        !await page.locator('.flow > div button, iframe').count() && !events().length);
    pass();

    begin('partial rejection retains the original position and reports only the usable game');
    changePage(data => {
        data.total = 2;
        data.items[0].link = 'https://other.invalid/play?private=fixture';
    });
    await mount({pageSize: 2});
    setSlotFault(null);
    check(await status.innerText() === '1 game loaded. 1 link blocked.');
    await until(() => shows().length === 1);
    await page.locator(card).click();
    await page.frameLocator('iframe').getByText('Game frame loaded').waitFor();
    await until(() => events().length === 2);
    check(events().map(r => r.event).join() === 'show,click' && events().every(r =>
        r.code === 200 && r.fields.content_ids === 'game-2' && r.fields.position === '2' &&
        r.fields.session_id && r.fields.session_id === shows()[0].fields.session_id));
    await page.keyboard.press('Escape');
    await page.locator('iframe').waitFor({state: 'detached'});
    pass();
}
