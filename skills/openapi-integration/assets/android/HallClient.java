package example.minigame;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.CookieHandler;
import java.net.HttpURLConnection;
import java.net.URL;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Collections;
import java.util.Map;
import java.util.TreeMap;

/** Blocking transport for one gameCenter placement. Use a worker thread. */
public final class HallClient {
    public enum Environment {
        TEST("https://openapi-sandbox.minigame.ai", "https://stats-sandbox.minigame.com"),
        PROD("https://openapi.minigame.ai", "https://stats.minigame.com");

        final String slots, reports;
        Environment(String slots, String reports) { this.slots = slots; this.reports = reports; }
    }

    public enum Event {
        SHOW("show"), CLICK("click");
        final String path;
        Event(String path) { this.path = path; }
    }

    interface Connection { HttpURLConnection open(URL url) throws IOException; }
    interface Json { String encode(Map<String, String> fields); }

    private final Environment env;
    private final String clientId, key, slot;
    private final Connection connection;
    final boolean eventsAuthorized;

    /** Call only after approving live reads for the selected environment. */
    public static HallClient authorizedRead(Environment env, String clientId, String key,
                                            String slot, boolean eventsAuthorized) {
        return new HallClient(env, clientId, key, slot, eventsAuthorized,
                url -> (HttpURLConnection) url.openConnection());
    }

    HallClient(Environment env, String clientId, String key, String slot,
               boolean eventsAuthorized, Connection connection) {
        if (env == null || clientId == null || !clientId.matches("[0-9]+") ||
                key == null || key.trim().isEmpty() || slot == null || slot.trim().isEmpty()) {
            throw new IllegalArgumentException("configuration");
        }
        this.env = env;
        this.clientId = clientId;
        this.key = key;
        this.slot = slot;
        this.eventsAuthorized = eventsAuthorized;
        this.connection = connection;
    }

    static String sign(String key, Map<String, String> fields, long seconds) {
        TreeMap<String, String> sorted = new TreeMap<>(fields);
        sorted.put("ts", Long.toString(seconds));
        for (String name : new String[]{"sign", "request_id", "event_id", "x-md-global-cid", "x-user-ip"}) {
            sorted.remove(name);
        }
        StringBuilder canonical = new StringBuilder();
        for (Map.Entry<String, String> field : sorted.entrySet()) {
            if (field.getValue() == null || field.getValue().isEmpty()) continue;
            if (canonical.length() > 0) canonical.append('&');
            canonical.append(field.getKey()).append('=').append(field.getValue());
        }
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            digest.update(key.getBytes(StandardCharsets.UTF_8));
            byte[] bytes = digest.digest(canonical.toString().getBytes(StandardCharsets.UTF_8));
            StringBuilder hex = new StringBuilder(64);
            for (byte b : bytes) {
                hex.append(Character.forDigit((b & 255) >>> 4, 16)).append(Character.forDigit(b & 15, 16));
            }
            return hex.toString();
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException("SHA-256 unavailable");
        }
    }

    // On Android the caller checks both JSON envelopes with the platform decoder.
    String load() throws IOException {
        Map<String, String> fields = Collections.singletonMap("slot_id", slot);
        return exchange(env.slots + "/openapi/v4/game/slot?slot_id=" + URLEncoder.encode(slot, "UTF-8"),
                fields, null);
    }

    String report(Event event, String requestId, Json json) throws IOException {
        if (!eventsAuthorized) throw new IOException("events disabled");
        Map<String, String> fields = new TreeMap<>();
        fields.put("content_ids", "game_center");
        fields.put("slot_id", slot);
        // Follow the JS SDK's optional session convention for this example.
        if (requestId != null && !requestId.isEmpty()) fields.put("session_id", requestId);
        return exchange(env.reports + "/api/wy/report/" + event.path, fields,
                json.encode(Collections.unmodifiableMap(fields)).getBytes(StandardCharsets.UTF_8));
    }

    private String exchange(String url, Map<String, String> fields, byte[] body) throws IOException {
        if (Thread.currentThread().isInterrupted()) throw new IOException("cancelled");
        // Never change global cookie policy. Use the host's isolated HTTP client if needed.
        if (CookieHandler.getDefault() != null) throw new IOException("ambient cookies");
        long seconds = System.currentTimeMillis() / 1000L;
        HttpURLConnection http = null;
        try {
            http = connection.open(new URL(url));
            http.setInstanceFollowRedirects(false);
            http.setUseCaches(false);
            http.setConnectTimeout(5000);
            http.setReadTimeout(5000);
            http.setRequestMethod(body == null ? "GET" : "POST");
            http.setRequestProperty("x-md-global-cid", clientId);
            http.setRequestProperty("ts", Long.toString(seconds));
            http.setRequestProperty("sign", sign(key, fields, seconds));
            if (body != null) {
                http.setRequestProperty("Content-Type", "application/json");
                http.setDoOutput(true);
                http.setFixedLengthStreamingMode(body.length);
                try (OutputStream out = http.getOutputStream()) { out.write(body); }
            }
            int status = http.getResponseCode();
            if (status < 200 || status >= 300) throw new IOException();
            try (InputStream in = http.getInputStream()) {
                ByteArrayOutputStream response = new ByteArrayOutputStream();
                byte[] buffer = new byte[4096];
                for (int n; (n = in.read(buffer)) != -1; ) {
                    if (Thread.currentThread().isInterrupted() || response.size() + n > 131072) {
                        throw new IOException();
                    }
                    response.write(buffer, 0, n);
                }
                return response.toString("UTF-8");
            }
        } catch (IOException failure) {
            throw new IOException("transport");
        } finally {
            if (http != null) http.disconnect();
        }
    }
}
