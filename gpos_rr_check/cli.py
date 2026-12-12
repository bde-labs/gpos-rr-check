"""Check the presentation of one saved GPOS line."""

import os
import sys


def finding(code):
    return 1, "error " + code + "\n"


def tokenize(data):
    tokens = []
    token = bytearray()
    quoted = False
    closed = False
    escaped = False
    string_error = False
    started = False
    was_quoted = False
    allowed = b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 \t-."\\+'
    for index, char in enumerate(data):
        if char == 13 or (char == 10 and index != len(data) - 1):
            return None, "bad-shape"
        if char == 10:
            continue
        if not quoted and (char in b'();' or (char not in allowed and not escaped)):
            return None, "bad-shape"
        if escaped:
            token.append(char)
            escaped = False
            continue
        if char == 92:
            if closed:
                string_error = True
            started = True
            token.append(char)
            escaped = True
            continue
        if char == 34:
            if quoted:
                quoted = False
                closed = True
            elif started:
                string_error = True
                quoted = True
            else:
                started = True
                quoted = True
                was_quoted = True
            continue
        if not quoted and char in b' \t':
            if started:
                tokens.append((bytes(token), was_quoted))
                token = bytearray()
                started = False
                was_quoted = False
                closed = False
            continue
        if closed:
            string_error = True
        started = True
        token.append(char)
    if quoted or string_error:
        return None, "bad-string"
    if started:
        tokens.append((bytes(token), was_quoted))
    return tokens, None


def decode(field):
    result = bytearray()
    index = 0
    while index < len(field):
        char = field[index]
        if char != 92:
            result.append(char)
            index += 1
            continue
        index += 1
        if index == len(field):
            return None
        char = field[index]
        if 48 <= char <= 57:
            digits = field[index:index + 3]
            if len(digits) != 3 or any(c < 48 or c > 57 for c in digits):
                return None
            value = int(digits)
            if value > 255:
                return None
            result.append(value)
            index += 3
        else:
            result.append(char)
            index += 1
    return bytes(result)


def number_parts(field):
    if field.startswith(b'-'):
        field = field[1:]
    parts = field.split(b'.')
    if len(parts) > 2 or any(not part or any(c < 48 or c > 57 for c in part) for part in parts):
        return None
    return parts


def in_range(parts, limit):
    magnitude = int(parts[0])
    return magnitude < limit or (magnitude == limit and (len(parts) == 1 or all(c == 48 for c in parts[1])))


def check_bytes(data):
    if len(data) > 4096:
        return finding("too-big")
    tokens, error = tokenize(data)
    if error:
        return finding(error)
    first = tokens[0] if tokens else (b'', False)
    type_word = not first[1] and bool(first[0]) and all(65 <= c <= 90 or 97 <= c <= 122 for c in first[0])
    is_gpos = type_word and first[0].lower() == b'gpos'
    if (len(tokens) == 3 and is_gpos) or (len(tokens) == 4 and not type_word) or len(tokens) not in (3, 4):
        return finding("bad-shape")
    if len(tokens) == 4:
        if not is_gpos:
            return finding("bad-type")
        tokens = tokens[1:]
    fields = []
    for token, _ in tokens:
        field = decode(token)
        if field is None:
            return finding("bad-escape")
        if len(field) > 255:
            return finding("bad-length")
        fields.append(field)
    numbers = [number_parts(field) for field in fields]
    if any(parts is None for parts in numbers):
        return finding("bad-number")
    if not in_range(numbers[0], 90) or not in_range(numbers[1], 180):
        return finding("bad-range")
    return 0, ""


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        print("gpos-rr-check FILE")
        return 0
    if len(argv) != 1:
        print("usage: gpos-rr-check FILE", file=sys.stderr)
        return 2
    fd = None
    try:
        fd = os.open(argv[0], os.O_RDONLY)
        data = bytearray()
        while len(data) < 4097:
            chunk = os.read(fd, 4097 - len(data))
            if not chunk:
                break
            data.extend(chunk)
    except OSError:
        code, output = finding("unreadable")
    else:
        code, output = check_bytes(bytes(data))
    finally:
        if fd is not None:
            os.close(fd)
    sys.stdout.write(output)
    return code


if __name__ == "__main__":
    sys.exit(main())
