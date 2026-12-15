// Applies names to the project. Input: a TSV of "<hex address>\t<name>[\t<kind>]" lines (kind "func"
// creates a function if there is none). tools/sig/find.py --names writes this file from sigs.json.
// Args: <names.tsv>
//@category OPFG
import java.io.BufferedReader;
import java.io.FileReader;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.SourceType;

public class ApplyNames extends GhidraScript {
    @Override
    public void run() throws Exception {
        int n = 0;
        try (BufferedReader br = new BufferedReader(new FileReader(getScriptArgs()[0]))) {
            String line;
            while ((line = br.readLine()) != null) {
                line = line.trim();
                if (line.isEmpty() || line.startsWith("#")) continue;
                String[] p = line.split("\t");
                Address ad = toAddr(Long.parseLong(p[0].replace("0x", ""), 16));
                boolean func = p.length > 2 && p[2].equals("func");
                Function f = getFunctionAt(ad);
                if (f == null && func) { disassemble(ad); f = createFunction(ad, p[1]); }
                if (f != null) f.setName(p[1], SourceType.USER_DEFINED);
                else createLabel(ad, p[1], true, SourceType.USER_DEFINED);
                n++;
            }
        }
        println("ApplyNames: " + n);
    }
}
