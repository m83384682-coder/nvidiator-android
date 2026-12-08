// Nvidiator Android: plain-Java formatting for the Python console's output list (v0.3), kept free of
// Android classes so it can be tested on a computer (see tests/java).
// Not affiliated with or endorsed by NV Access. Licensed under the GNU GPL version 2.
package com.irondonkey.nvidiator;

import java.util.ArrayList;
import java.util.List;

public final class ConsoleFormat {
    public static final int MAX_CODE = 160;

    /**
     * The one line that shows the code that was run: ">>> " and the code with its lines joined.
     * A line ending in ":" is followed by a space, other lines by "; ", and indentation is dropped,
     * so "for i in range(3):\n    print(i)" becomes ">>> for i in range(3): print(i)".
     */
    public static String codeLine(String prompt, String code) {
        String p = prompt == null || prompt.trim().isEmpty() ? ">>>" : prompt.trim();
        StringBuilder sb = new StringBuilder();
        String[] lines = code.replace("\r\n", "\n").replace('\r', '\n').split("\n");
        for (String raw : lines) {
            String l = raw.trim();
            if (l.isEmpty()) continue;
            if (sb.length() > 0) {
                char last = sb.charAt(sb.length() - 1);
                sb.append(last == ':' ? " " : "; ");
            }
            sb.append(l);
        }
        String s = sb.toString();
        if (s.length() > MAX_CODE) s = s.substring(0, MAX_CODE - 1).trim() + "\u2026";
        return s.isEmpty() ? p : p + " " + s;
    }

    /** Whether a chunk from NVDA's console is its echo of the typed code (shown by codeLine instead). */
    public static boolean isEcho(String chunk) {
        return chunk.startsWith(">>> ") || chunk.startsWith("... ") || chunk.equals(">>>\n") || chunk.equals("...\n");
    }

    /** Splits the console's output stream into lines. Chunks arrive in any size; a partial line waits. */
    public static final class LineSplitter {
        private final StringBuilder partial = new StringBuilder();

        /** Adds a chunk and returns the lines it completed (without their line breaks). */
        public List<String> feed(String chunk) {
            List<String> out = new ArrayList<>();
            for (int i = 0; i < chunk.length(); i++) {
                char c = chunk.charAt(i);
                if (c == '\r') continue;
                if (c == '\n') { out.add(expandTabs(partial.toString())); partial.setLength(0); }
                else partial.append(c);
            }
            return out;
        }

        /** The line still being written, or "" */
        public String pending() { return expandTabs(partial.toString()); }

        /** Ends the current partial line, if any. */
        public String flush() {
            String s = partial.length() == 0 ? null : expandTabs(partial.toString());
            partial.setLength(0);
            return s;
        }
    }

    static String expandTabs(String s) {
        if (s.indexOf('\t') < 0) return s;
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < s.length(); i++) {
            char c = s.charAt(i);
            if (c == '\t') { do sb.append(' '); while (sb.length() % 4 != 0); } else sb.append(c);
        }
        return sb.toString();
    }
}
