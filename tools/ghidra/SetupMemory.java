// Pre-script for a 3DS code.bin imported as a raw binary at 0x00100000.
// Splits the single block into .text/.rodata/.data, adds .bss, marks the entry point,
// and sets the analysis options used for the engine map.
// Args: <text_size> <rodata_addr> <data_addr> <bss_size>   (hex, from docs/TARGETS.md)
//@category OPFG
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.mem.Memory;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.SourceType;

public class SetupMemory extends GhidraScript {
    private long hex(String s) { return Long.parseLong(s.replace("0x", "").replace("0X", ""), 16); }

    @Override
    public void run() throws Exception {
        String[] a = getScriptArgs();
        if (a.length < 4) throw new IllegalArgumentException("args: text_size rodata_addr data_addr bss_size");
        long rodata = hex(a[1]), data = hex(a[2]), bssSize = hex(a[3]);
        Memory mem = currentProgram.getMemory();
        MemoryBlock all = mem.getBlock(toAddr(0x100000));
        if (all == null) throw new IllegalStateException("nothing loaded at 0x100000");
        long end = all.getEnd().getOffset() + 1;
        if (mem.getBlock(toAddr(rodata)) == all) {
            mem.split(all, toAddr(rodata));
            mem.split(mem.getBlock(toAddr(rodata)), toAddr(data));
        }
        MemoryBlock text = mem.getBlock(toAddr(0x100000));
        MemoryBlock ro = mem.getBlock(toAddr(rodata));
        MemoryBlock rw = mem.getBlock(toAddr(data));
        text.setName(".text"); text.setRead(true); text.setWrite(false); text.setExecute(true);
        ro.setName(".rodata"); ro.setRead(true); ro.setWrite(false); ro.setExecute(false);
        rw.setName(".data"); rw.setRead(true); rw.setWrite(true); rw.setExecute(false);
        if (mem.getBlock(".bss") == null) {
            long bssLen = (bssSize + 0xFFF) & ~0xFFFL;
            MemoryBlock bss = mem.createUninitializedBlock(".bss", toAddr(end), bssLen, false);
            bss.setRead(true); bss.setWrite(true); bss.setExecute(false);
        }
        Address entry = toAddr(0x100000);
        currentProgram.getSymbolTable().addExternalEntryPoint(entry);
        currentProgram.getSymbolTable().createLabel(entry, "_start", SourceType.USER_DEFINED);
        setAnalysisOption(currentProgram, "ARM Aggressive Instruction Finder", "true");
        setAnalysisOption(currentProgram, "Decompiler Parameter ID", "false");
        setAnalysisOption(currentProgram, "Non-Returning Functions - Discovered", "false");
        println("memory: text " + text.getStart() + "-" + text.getEnd() + " rodata " + ro.getStart()
            + " data " + rw.getStart() + " bss " + toAddr(end) + "+" + Long.toHexString(bssSize));
    }
}
