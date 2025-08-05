import sys
import re
from typing import Sequence, Tuple, List, Callable


__interval_patt = re.compile("^(\\S+) --> (\\S+)$")
__timestamp_patt = re.compile("^(\\d{2}):(\\d{2}):(\\d{2})([\\.,](\\d{3}))?$")
SRT = Sequence[Tuple[Tuple[float, float], Sequence[str]]]


def load_text_file(path: str) -> Sequence[str]:
    with open(path, "rt") as f:
        return f.read().splitlines()


def parse_timestamp(s: str) -> float:
    m = __timestamp_patt.match(s)
    return int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + (int(m[5])/1000 if m[5] else 0)


def parse_interval(s: str) -> Tuple[float, float]:
    m = __interval_patt.match(s)
    t0 = parse_timestamp(m[1])
    t1 = parse_timestamp(m[2])
    return (t0, t1)


def parse_srt(lines: Sequence[str]) -> SRT:
    res = []
    expected = 1
    buf = ()

    def flush():
        nonlocal res, expected, buf
        assert len(buf) > 2, "Truncated data"
        assert len(res) == int(buf[0]) - 1, "Wrong subtitle number: {}".format(buf[0])
        ts = parse_interval(buf[1])
        assert ts[0] < ts[1], "Negative interval: {}".format(buf[1])
        res += [(ts, buf[2:])]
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


def transform_time(srt: SRT, fn: Callable[[float], float]) -> SRT:
    return [((fn(s[0][0]), fn(s[0][1])),) + s[1:] for s in srt]


def format_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t - h*3600) // 60)
    s = int(t - h*3600 - m*60)
    u = int((t - h*3600 - m*60 - s) * 1000)
    return "{:02d}:{:02d}:{:02d},{:03d}".format(h, m, s, u)


def format_srt(srt: SRT) -> List[str]:
    tmp = [[str(i + 1), "{} --> {}".format(format_time(e[0][0]), format_time(e[0][1]))] +
        list(e[1]) + [""] for i, e in enumerate(srt)]
    return [item for sublist in tmp for item in sublist]


def calculate_time_correction_offset_and_scale(v0: float, d0: float, v1: float, d1: float) -> Tuple[float, float]:
    s0, s1 = v0 - d0, v1 - d1
    scale = (v1 - v0) / (s1 - s0)
    offset = v0 - s0*scale
    return scale, offset


def main(argv: Sequence[str]):
    # To calculate offset and scale you need two points, preferrably one at the beginning and one at the end.
    # v0 and v1 are timestamps at the video start and end, and d0 and d1 are subtitle offsets in seconds
    # (as you need to enter them in VLC adjustments).

    v0 = parse_timestamp(argv[0])
    d0 = float(argv[1])
    v1 = parse_timestamp(argv[2])
    d1 = float(argv[3])
    scale, offset = calculate_time_correction_offset_and_scale(v0, d0, v1, d1)

    lines_in = sys.stdin.read().splitlines()
    srt_in = parse_srt(lines_in)
    srt_out = transform_time(srt_in, lambda t: offset + t * scale)
    lines_out = format_srt(srt_out)
    for line in lines_out:
        print(line)


if __name__ == '__main__':
    main(sys.argv[1:])
