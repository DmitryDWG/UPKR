"""Generate three MACRO-11 source files for a self-checking RT-11 example."""
import argparse
from pathlib import Path
import struct
import subprocess
import tempfile

demo = """\
        .TITLE  DEMO
        .MCALL  .SETTOP,.PRINT,.EXIT
        .GLOBL  UNPACK
START:  MOV     #63000,R0
        .SETTOP
        CMP     R0,#63000
        BLO     FAIL
        MOV     #2,PASS
AGAIN:  MOV     #40000,R0
        MOV     #4096.,R1
1$:     MOV     #125252,(R0)+
        SOB     R1,1$
        CALL    UNPACK
        MOV     #40000,R0
        CLR     R1
2$:     CMPB    (R0)+,R1
        BNE     FAIL
        INC     R1
        CMP     R1,#8192.
        BLO     2$
        DEC     PASS
        BNE     AGAIN
        .PRINT  #OK
        .EXIT
FAIL:   .PRINT  #ERR
        .EXIT
PASS:   .WORD   0
OK:     .ASCIZ  /UPKR: 8192 bytes OK twice/
ERR:    .ASCIZ  /UPKR: bad data or low memory/
        .EVEN
        .END    START
"""


def write(name, source):
    Path(name).write_bytes(source.replace('\n', '\r\n').encode('ascii'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packer', type=Path)
    parser.add_argument('--fast', action='store_true')
    args = parser.parse_args()
    base = Path(__file__).resolve().parent
    decoder = base / ('unpack_fast.mac' if args.fast else 'unpack.mac')
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / 'data.bin'
        packed = Path(tmp) / 'data.upk'
        raw.write_bytes(bytes(range(256)) * 32)
        subprocess.run([args.packer.resolve(), raw, packed], check=True)
        data = packed.read_bytes()
    if not data or len(data) % 2 or len(data) > 8192:
        raise ValueError('Expected an even-sized UPKR-BK stream of at most 8192 bytes')
    words = [format(n, 'o') for n, in struct.iter_unpack('<H', data)]
    lines = ['\t.word\t' + ','.join(words[i:i+8]) for i in range(0, len(words), 8)]
    write('DEMO.MAC', demo)
    write('DECOD.MAC', 'work=60000\noutend=60000\n' + decoder.read_text('ascii'))
    write('DATA.MAC', '\n'.join(lines + ['pkend::', '\t.end', '']))


if __name__ == '__main__':
    main()
