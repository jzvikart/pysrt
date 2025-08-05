from typing import Sequence, Tuple, List
import sys
import re


_ts_patt = re.compile("^(\\S+) --> (\\S+)$")
_time_patt = re.compile("^(\\d{2}):(\\d{2}):(\\d{2})[\\.,](\\d{3})$")
SRT = Sequence[Tuple[Tuple[float, float], Sequence[str]]]


def load_text_file(path: str) -> Sequence[str]:
    with open(path, "rt") as f:
        return f.read().splitlines()


def parse_timestamp(s: str) -> float:
    m = _time_patt.match(s)
    t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4])/1000
    return t


def parse_interval(s: str) -> Tuple[float, float]:
    m = _ts_patt.match(s)
    t0 = parse_timestamp(m[1])
    t1 = parse_timestamp(m[2])
    return (t0, t1)


def parse_srt(lines: Sequence[str]) -> SRT:
    res = []
    expected = 1
    buf = ()

    def flush():
        nonlocal res, expected, buf
        assert len(res) == int(buf[0]) - 1
        ts = parse_interval(buf[1])
        lines = buf[2:]
        entry = (ts, lines)
        res += [entry]
        expected += 1
        buf = ()

    for line in lines:
        if not line:
            flush()
        else:
            buf += (line,)
    if buf:
        flush()

    return res


def transform_time(srt: SRT, offset: float, scale: float) -> SRT:
    return [((offset + s[0][0] * scale, offset + s[0][1] * scale),) + s[1:] for s in srt]


def format_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t - h*3600) // 60)
    s = int(t - h*3600 - m*60)
    u = int((t - h*3600 - m*60 - s) * 1000)
    return "{:02d}:{:02d}:{:02d},{:03d}".format(h, m, s, u)


def write_srt(srt: SRT) -> List[str]:
    tmp = [[str(i + 1), "{} --> {}".format(format_time(e[0][0]), format_time(e[0][1]))] +
        list(e[1]) + [""] for i, e in enumerate(srt)]
    return [item for sublist in tmp for item in sublist]


def main():
    # To calculate offset and scale you need two points, preferrably one at the beginning and one at the end.
    # v0 and d0 are video time and subtitle offset in VLC at the beginning (in seconds)
    # v1 and d1 are video time and subtitle offset in VLC at the end (in seconds)
    # s0, s1 = v0 - d0, v1 - d1
    # scale = (v1 - v0) / (s1 - s0) = (v1 - v0) / (v1 - d1 - v0 + d0)
    # offset = v0 - s0*scale = d0*scale
    offset = float(sys.argv[1])
    scale = float(sys.argv[2])
    lines = sys.stdin.read().splitlines()
    srt = parse_srt(lines)
    dst = transform_time(srt, offset, scale)
    out = write_srt(dst)
    for line in out:
        print(line)


if __name__ == '__main__':
    main()
