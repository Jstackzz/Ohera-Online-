// Writes every user-defined or string-derived name in the project as "<hex address>\t<name>\t<func|data>".
// Args: <out.tsv>
//@category OPFG
import java.io.File;
import java.io.PrintWriter;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.symbol.SourceType;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;
import ghidra.program.model.symbol.SymbolType;

public class ExportNames extends GhidraScript {
    @Override
    public void run() throws Exception {
        try (PrintWriter pw = new PrintWriter(new File(getScriptArgs()[0]), "UTF-8")) {
            SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
            while (it.hasNext()) {
                Symbol s = it.next();
                if (!s.getAddress().isMemoryAddress()) continue;
                boolean fn = s.getSymbolType() == SymbolType.FUNCTION;
                if (s.getSource() == SourceType.USER_DEFINED
                        || (fn && s.getSource() == SourceType.ANALYSIS && !s.getName().startsWith("FUN_"))) {
                    pw.printf("%08X\t%s\t%s%n", s.getAddress().getOffset(), s.getName(), fn ? "func" : "data");
                }
            }
        }
    }
}
