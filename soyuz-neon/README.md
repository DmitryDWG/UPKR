# UPKR for the Soyuz-Neon (N1806VM2)

Two callable MACRO-11 decoders for CPUs with EIS (`MUL`, `ASH`). They use
the same reverse stream as `upkr-bk`. The original BK-0010 needs the
decoders in [unpacker](../unpacker/). These routines can run from ROM
and can be called repeatedly. They return to the caller and leave all
decoded bytes in memory, including any BIN header.

| Source | Code | Workspace range (octal, inclusive) |
| --- | ---: | --- |
| unpack.mac | 248 bytes | WORK through WORK+1405 |
| unpack_fast.mac | 482 bytes | WORK through WORK+2601 |

The compact version reads bytes and updates word probabilities using
arithmetic. The fast version reads aligned words, inlines the bit decoder,
and builds two byte transition tables on every call. Both multiply
unsigned byte values held in positive 16-bit registers.

## Calling convention

* Define `OUTEND` at assembly time, one byte beyond the intended output.
  Set `WORK` to an available RAM address (default 130000 octal).
  Align WORK to 400 octal for either version.
* Export `PKEND::` immediately after the packed stream in the data
  module. Keep the stream word-aligned, including the leading pad byte
  produced by the packer for an odd number of bytes.
* Provide a valid stack and use `CALL UNPACK`. R0 through R5 and flags
  are clobbered. Keep code, input, output, workspace and stack separate.
  Both input and output advance towards lower addresses. The first
  output byte ends up at OUTEND minus the original length.
* Use a known-good stream and allocate the full output in advance.
  The routines perform no length or bounds checks.

## RT-11 example

Run the following in a scratch directory with Python 3 and a built
copy of the repository's packer. The script writes DEMO.MAC, DECOD.MAC
and DATA.MAC with CRLF line endings. Use short paths for RT-11.

    python /path/to/soyuz-neon/demo.py /path/to/upkr-bk --fast

Omit `--fast` for the compact routine. Assemble and link on RT-11.

    MAC DEMO/OBJ
    MAC DECOD/OBJ
    MAC DATA/OBJ
    LINK DEMO,DECOD,DATA
    RUN DEMO

The example unpacks a repeating 0..255 pattern twice to 040000..057777,
checking every byte on each pass. It needs memory through 063000 octal.
Expected output is `UPKR: 8192 bytes OK twice`.

## Measurements

On a physical Soyuz-Neon running RT-11 from RAM, a 10,006-byte stream
expanded to 25,600 bytes. Each timing includes decoder initialization.
The harness checks all bytes against a reference file outside the timed
interval. The BK routines used relocated buffers and returned at Done
instead of launching the decoded BIN file.

| Routine | Three runs (RT-11 ticks) | Approx. seconds per call |
| --- | --- | ---: |
| Original compact | 656, 656, 656 | 13.1 |
| Original fast | 342, 342, 342 | 6.8 |
| VM2 compact | 397, 397, 398 | 7.9 |
| VM2 fast | 236, 236, 236 | 4.7 |

The clock measured about 50 ticks/s. These timings compare whole
implementations. Changing just the arithmetic in the original compact
routine to MUL and ASH gave 460 ticks. Replacing square-table multiplication
and the four shifts in the original fast routine gave 316, 315, 315 ticks.
The additional speedup in the VM2 fast routine includes changes to
the bit reader, inlining and probability representation.
