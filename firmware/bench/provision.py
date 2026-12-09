"""Run on the Mac with both boards connected; preserves their existing main.py.
Only for unpaired boards: boards already paired for the bench firmware keep their key and
boot counter, and protocol 1.0 derives new keys from that pairing."""
import argparse
from pathlib import Path
import secrets
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
BOARDS = (("id:58:E6:C5:10:49:DC", "ESP32-C6"), ("id:44:B1:76:19:3C:98", "ESP32-C3"))


def device(port, *args):
    subprocess.run(["mpremote", "connect", port, *args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--c3-pair", nargs=2, metavar=("PUMP_PORT", "SWITCH_PORT"),
                        help="pair two unpaired ESP32-C3 boards by mpremote port or id")
    args = parser.parse_args()
    boards = BOARDS
    if args.c3_pair:
        if args.c3_pair[0] == args.c3_pair[1]:
            parser.error("Specify two different boards")
        boards = [(port, "ESP32-C3") for port in args.c3_pair]
    # A new key for each complete pairing. Never reset a counter under an old key.
    for port, model in boards:
        device(port, "exec", "import os, cryptolib, hashlib, esp32; "
               + "assert %r in os.uname().machine; " % model
               + "assert 'pump-pair.key' not in os.listdir('/'), 'Board is already paired'; "
               + "from binascii import hexlify; "
               + "assert hexlify(cryptolib.aes(bytes(32), 1).encrypt(bytes(32))) == "
               + "b'dc95c078a2408989ad48a21492842087' * 2, 'AES-256 self-test failed'")
    if args.c3_pair:
        ids = [subprocess.check_output(
            ["mpremote", "connect", port, "exec",
             "import machine, binascii; print(binascii.hexlify(machine.unique_id()).decode())"]
        ).strip() for port, _ in boards]
        if ids[0] == ids[1] or any(len(uid) != 12 for uid in ids):
            parser.error("Two distinct six-byte hardware IDs are required")
    with tempfile.TemporaryDirectory() as directory:
        key = Path(directory) / "pair.key"
        key.write_bytes(secrets.token_bytes(32))
        for port, _ in boards:
            device(port, "fs", "cp", str(key), ":/pump-pair.new")
            device(port, "exec",
                   "import os, esp32; assert 'pump-pair.key' not in os.listdir('/'); "
                   "assert os.stat('/pump-pair.new')[6] == 32; "
                   "n=esp32.NVS('pump_pair'); n.set_i32('boot',0); n.commit(); "
                   "os.rename('/pump-pair.new','/pump-pair.key')")
    print("Both boards paired. Install the bench modules next.")


if __name__ == "__main__":
    main()
