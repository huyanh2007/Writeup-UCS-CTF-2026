#!/usr/bin/env python3
import os
import sys

def encrypt(data: bytes, key: bytes) -> bytes:
    return bytes([b ^ k for b, k in zip(data, key)])

def main():
    if not os.path.exists("notice.txt") or not os.path.exists("flag.txt"):
        sys.exit(1)

    with open("notice.txt", "rb") as f:
        notice = f.read().strip()

    with open("flag.txt", "rb") as f:
        flag = f.read().strip()

    max_len = max(len(notice), len(flag))
    keystream = os.urandom(max_len)

    c1 = encrypt(notice, keystream)
    c2 = encrypt(flag, keystream)

    with open("notice.enc", "w") as f:
        f.write(c1.hex() + "\n")

    with open("flag.enc", "w") as f:
        f.write(c2.hex() + "\n")

if __name__ == "__main__":
    main()
