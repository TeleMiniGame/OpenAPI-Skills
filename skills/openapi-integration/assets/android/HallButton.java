package example.minigame;

import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewParent;
import java.net.URI;
import java.util.concurrent.Executor;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Future;
import java.util.concurrent.RejectedExecutionException;
import org.json.JSONObject;
import org.json.JSONTokener;

/** One host-owned button. Bind, update visibility and dispose on the main thread. */
public final class HallButton {
    public interface Host {
        boolean allows(URI target);
        boolean open(URI target); // true once navigation has started
        void failure(String stage);
    }

    /** App-scoped, thread-safe observer. Do not retain the screen here. */
    public interface Receipts { void result(HallClient.Event event, boolean accepted); }

    private final View button;
    private final Host host;
    private final HallClient client;
    private final ExecutorService reads;
    private final Executor events;
    private final Receipts receipts;
    private final Handler main = new Handler(Looper.getMainLooper());
    private int generation;
    private Future<?> loading;
    private URI target;
    private String requestId;
    private long loadedAt;
    private boolean shown, opening, disposed;

    public HallButton(View button, Host host, HallClient client, ExecutorService reads,
                      Executor events, Receipts receipts) {
        this.button = button;
        this.host = host;
        this.client = client;
        this.reads = reads;
        this.events = events;
        this.receipts = receipts;
        button.setEnabled(false);
        button.setOnClickListener(v -> click());
    }

    private static JSONObject success(String raw) throws Exception {
        JSONTokener tokener = new JSONTokener(raw);
        JSONObject envelope = (JSONObject) tokener.nextValue();
        if (tokener.nextClean() != 0 || !Integer.valueOf(200).equals(envelope.get("code"))) {
            throw new IllegalArgumentException();
        }
        return envelope.getJSONObject("data");
    }

    public void load() {
        if (disposed) return;
        int ticket = ++generation;
        if (loading != null) loading.cancel(true);
        target = null;
        button.setEnabled(false);
        try {
            loading = reads.submit(() -> {
                try {
                    JSONObject data = success(client.load());
                    if (!Integer.valueOf(0).equals(data.get("total")) ||
                            data.getJSONArray("items").length() != 0) throw new IllegalArgumentException();
                    URI url = new URI((String) data.get("hall_url"));
                    String id = data.isNull("request_id") ? null : (String) data.get("request_id");
                    if (!"https".equalsIgnoreCase(url.getScheme()) || url.getHost() == null ||
                            url.getRawUserInfo() != null) throw new IllegalArgumentException();
                    long fetched = SystemClock.elapsedRealtime();
                    main.post(() -> {
                        if (ticket != generation) return;
                        if (!host.allows(url)) { host.failure("destination"); return; }
                        target = url;
                        loadedAt = fetched;
                        requestId = id;
                        button.setEnabled(true);
                    });
                } catch (Exception invalid) {
                    main.post(() -> { if (ticket == generation) host.failure("load"); });
                }
            });
        } catch (RejectedExecutionException busy) { host.failure("load"); }
    }

    private boolean current() {
        if (disposed || target == null) return false;
        if (SystemClock.elapsedRealtime() - loadedAt < 86400000L) return true;
        load(); // no navigation until a fresh destination is ready
        return false;
    }

    /** Invoke after rendering and on visibility changes. Include lifecycle, overlays and active tab. */
    public void visibilityChanged(boolean foregroundAndUncovered) {
        if (!foregroundAndUncovered || !current() || shown || opening || !button.isShown() ||
                !button.hasWindowFocus() || !button.getGlobalVisibleRect(new Rect())) return;
        for (View node = button; node != null; ) {
            if (node.getAlpha() <= 0f) return;
            ViewParent parent = node.getParent();
            node = parent instanceof View ? (View) parent : null;
        }
        shown = true;
        enqueue(client, events, receipts, HallClient.Event.SHOW, requestId);
    }

    private void click() {
        if (opening || !current() || !button.isEnabled()) return;
        URI destination = target;
        String id = requestId;
        opening = true;
        boolean started;
        try { started = host.allows(destination) && host.open(destination); }
        catch (RuntimeException failure) { started = false; }
        if (started) enqueue(client, events, receipts, HallClient.Event.CLICK, id);
        else { opening = false; host.failure("open"); }
    }

    public void returned() { opening = false; }

    private static void enqueue(HallClient client, Executor queue, Receipts receipts,
                                HallClient.Event event, String id) {
        if (!client.eventsAuthorized) return;
        try {
            queue.execute(() -> {
                boolean accepted;
                try {
                    JSONObject data = success(client.report(event, id, f -> new JSONObject(f).toString()));
                    Object count = data.get("received");
                    accepted = Integer.valueOf(1).equals(count);
                } catch (Exception failure) { accepted = false; }
                receipts.result(event, accepted);
            });
        } catch (RejectedExecutionException busy) { receipts.result(event, false); }
    }

    public void dispose() {
        disposed = true;
        generation++;
        if (loading != null) loading.cancel(true);
        target = null;
        button.setOnClickListener(null);
        button.setEnabled(false);
    }
}
