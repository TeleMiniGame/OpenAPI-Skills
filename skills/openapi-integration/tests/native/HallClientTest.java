package example.minigame;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.Proxy;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Base64;
import java.util.HashMap;
import java.util.Map;

public final class HallClientTest {
    private static void check(boolean passed) {
        if (!passed) throw new AssertionError();
    }

    private static String decode(String input) {
        return new String(Base64.getDecoder().decode(input), StandardCharsets.UTF_8);
    }

    private static void vectors() throws IOException {
        BufferedReader input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        int tested = 0;
        for (String line; (line = input.readLine()) != null; ) {
            String[] column = line.split("\t", -1);
            Map<String, String> fields = new HashMap<>();
            for (int i = 3; i < column.length; i += 2) {
                fields.put(column[i], column[i+1].equals("-") ? null : decode(column[i+1]));
            }
            check(HallClient.sign(decode(column[2]), fields, Long.parseLong(column[0])).equals(column[1]));
            tested++;
        }
        check(tested >= 9);
    }

    // Only these fixed test values. Production uses Android's JSONObject encoder.
    private static String fixtureJson(Map<String, String> fields) {
        check(fields.size() == 3 && "game_center".equals(fields.get("content_ids")) &&
                "demo +/测试&".equals(fields.get("slot_id")) && "fixture".equals(fields.get("session_id")));
        return "{\"slot_id\":\"demo +/测试&\",\"session_id\":\"fixture\",\"content_ids\":\"game_center\"}";
    }

    public static void main(String[] args) throws Exception {
        vectors();
        int port = Integer.parseInt(args[0]);
        HallClient.Connection loopback = url -> {
            boolean read = url.getPath().equals("/openapi/v4/game/slot");
            check(url.getProtocol().equals("https") && url.getPort() == -1);
            check(url.getHost().equals(read ? "openapi-sandbox.minigame.ai" : "stats-sandbox.minigame.com"));
            URL local = new URL("http", "127.0.0.1", port, url.getFile());
            return (HttpURLConnection) local.openConnection(Proxy.NO_PROXY);
        };
        HallClient client = new HallClient(HallClient.Environment.TEST, "9007199254740993123",
                "fixture-only", "demo +/测试&", true, loopback);
        HallClient readOnly = new HallClient(HallClient.Environment.TEST, "9007199254740993123",
                "fixture-only", "demo +/测试&", false, url -> { throw new AssertionError(); });
        try {
            readOnly.report(HallClient.Event.SHOW, "fixture", HallClientTest::fixtureJson);
            throw new AssertionError();
        } catch (IOException disabled) { check(disabled.getMessage().equals("events disabled")); }

        check(client.load().contains("\"hall_url\":\"https://example.invalid/entry?source=demo\""));
        for (HallClient.Event event : HallClient.Event.values()) {
            check(client.report(event, "fixture", HallClientTest::fixtureJson).contains("\"received\":1"));
        }
        for (int failure = 0; failure < 3; failure++) {
            try { client.load(); throw new AssertionError(); }
            catch (IOException expected) { check(expected.getMessage().equals("transport")); }
        }
    }
}
