// Names functions from the strings they reference:
//   - a source path ("...\obj_Command.cpp", "inet_Api.cpp")      -> <stem>__<addr>
//   - a "Class::Method" trace string (NEX/Pia job names)         -> Class__Method (suffix __<addr> if taken)
// Strings in this program sit in literal pools inside .text and are mostly not typed by the analysis, so the
// script scans the raw bytes for them and follows the references to each string start.
// Only functions that still have a default FUN_ name are renamed. Writes the list it applied to <out.tsv>
// (addresses and identifiers only).
// Args: <out.tsv>
//@category OPFG
import java.io.File;
import java.io.PrintWriter;
import java.util.HashSet;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.SourceType;

public class NameFromStrings extends GhidraScript {
    @Override
    public void run() throws Exception {
        Pattern src = Pattern.compile("([A-Za-z0-9_]+)\\.(cpp|c|h)$");
        Pattern meth = Pattern.compile("^([A-Z][A-Za-z0-9_]+)::([A-Za-z_][A-Za-z0-9_]+)");
        Set<String> used = new HashSet<>();
        int n = 0;
        try (PrintWriter pw = new PrintWriter(new File(getScriptArgs()[0]), "UTF-8")) {
            for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
                if (!b.isInitialized()) continue;
                byte[] buf = new byte[(int) b.getSize()];
                b.getBytes(b.getStart(), buf);
                int i = 0;
                while (i < buf.length) {
                    int j = i;
                    while (j < buf.length && buf[j] >= 0x20 && buf[j] < 0x7F) j++;
                    if (j - i >= 6 && j < buf.length && buf[j] == 0) {
                        String s = new String(buf, i, j - i, "US-ASCII");
                        String name = null; boolean unique = false;
                        Matcher m = meth.matcher(s);
                        if (m.find()) { name = m.group(1) + "__" + m.group(2); unique = true; }
                        else { m = src.matcher(s); if (m.find()) name = m.group(1); }
                        if (name != null) {
                            Address sa = b.getStart().add(i);
                            for (Reference r : getReferencesTo(sa)) {
                                Function f = getFunctionContaining(r.getFromAddress());
                                if (f == null || !f.getName().startsWith("FUN_")) continue;
                                String nm = name;
                                if (!unique || used.contains(nm)) nm = name + "__" + f.getEntryPoint();
                                used.add(nm);
                                f.setName(nm, SourceType.ANALYSIS);
                                pw.printf("%08X\t%s\tfunc%n", f.getEntryPoint().getOffset(), nm);
                                n++;
                            }
                        }
                    }
                    i = j + 1;
                }
            }
        }
        println("NameFromStrings: " + n);
    }
}
