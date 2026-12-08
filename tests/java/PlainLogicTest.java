// Nvidiator Android: computer tests for the plain-Java logic (v0.3).
// Run: tests/java/run.sh
import com.irondonkey.nvidiator.ConsoleFormat;
import com.irondonkey.nvidiator.FlowLogic;
import java.util.Arrays;
import java.util.List;

public class PlainLogicTest {
    static int passed = 0, failed = 0;

    static void eq(String name, Object want, Object got) {
        if (want.equals(got)) passed++;
        else { failed++; System.out.println("FAIL " + name + ": want <" + want + "> got <" + got + ">"); }
    }

    public static void main(String[] a) {
        // Wrap / next element: option off keeps NVDA's "no next".
        eq("off forward", -1, FlowLogic.edgeTarget(5, 4, 1, false, -1, -1));
        eq("off back", -1, FlowLogic.edgeTarget(5, 0, -1, false, 1, 3));
        // Native list without a web view wraps around.
        eq("native wrap forward", 0, FlowLogic.edgeTarget(5, 4, 1, true, -1, -1));
        eq("native wrap back", 4, FlowLogic.edgeTarget(5, 0, -1, true, -1, -1));
        // Chrome: toolbar 0, web 1..6, bottom bar 7. End of the standard view goes into the web page.
        eq("chrome end forward into web", 1, FlowLogic.edgeTarget(8, 7, 1, true, 1, 6));
        eq("chrome start back into web", 6, FlowLogic.edgeTarget(8, 0, -1, true, 1, 6));
        // Web content is last in the window: end of the page wraps to its first item.
        eq("web end wraps", 2, FlowLogic.edgeTarget(9, 8, 1, true, 2, 8));
        eq("web start wraps back", 8, FlowLogic.edgeTarget(9, 2, -1, true, 2, 8));
        // Single item: nothing to move to.
        eq("single item", -1, FlowLogic.edgeTarget(1, 0, 1, true, -1, -1));
        eq("no navigator", 0, FlowLogic.edgeTarget(3, -1, 1, true, -1, -1));
        eq("empty", -1, FlowLogic.edgeTarget(0, -1, 1, true, -1, -1));
        eq("firstFlagged fwd", 1, FlowLogic.firstFlagged(new boolean[]{false, true, true, false}, 1));
        eq("firstFlagged back", 2, FlowLogic.firstFlagged(new boolean[]{false, true, true, false}, -1));
        eq("firstFlagged none", -1, FlowLogic.firstFlagged(new boolean[]{false, false}, 1));
        // Auto scroll (0.2) still behaves.
        eq("autoscroll", true, FlowLogic.shouldAutoScroll(true, true, true, false));
        eq("autoscroll next inside", false, FlowLogic.shouldAutoScroll(true, true, true, true));
        List<String> before = Arrays.asList("a", "b", "c"), after = Arrays.asList("b", "c", "d", "e");
        eq("pick after scroll", 2, FlowLogic.pickAfterScroll(before, after, 2, 1));

        // Console formatting.
        eq("code one line", ">>> print(1)", ConsoleFormat.codeLine(">>>", "print(1)"));
        eq("code block", ">>> for i in range(3): print(i)", ConsoleFormat.codeLine(">>>", "for i in range(3):\n    print(i)\n"));
        eq("code statements", ">>> x = 1; y = 2; print(x + y)", ConsoleFormat.codeLine(">>>", "x = 1\n\ny = 2\nprint(x + y)"));
        eq("code empty", ">>>", ConsoleFormat.codeLine(">>>", "  \n"));
        String longCode = "x = '" + new String(new char[300]).replace('\0', 'a') + "'";
        String cl = ConsoleFormat.codeLine(">>>", longCode);
        eq("code truncated", true, cl.endsWith("\u2026") && cl.length() <= ConsoleFormat.MAX_CODE + 4);
        eq("echo", true, ConsoleFormat.isEcho(">>> print(1)\n"));
        eq("echo cont", true, ConsoleFormat.isEcho("... print(1)\n"));
        eq("not echo", false, ConsoleFormat.isEcho("1\n"));
        ConsoleFormat.LineSplitter sp = new ConsoleFormat.LineSplitter();
        eq("split 1", Arrays.asList("0", "1"), sp.feed("0\n1\n2"));
        eq("split pending", "2", sp.pending());
        eq("split 2", Arrays.asList("2x", ""), sp.feed("x\n\n"));
        eq("split tabs", Arrays.asList("a   b"), sp.feed("a\tb\r\n"));
        eq("split flush none", true, sp.flush() == null);
        sp.feed("tail");
        eq("split flush", "tail", sp.flush());

        System.out.println("Plain Java logic: " + passed + " passed, " + failed + " failed");
        if (failed > 0) System.exit(1);
    }
}
