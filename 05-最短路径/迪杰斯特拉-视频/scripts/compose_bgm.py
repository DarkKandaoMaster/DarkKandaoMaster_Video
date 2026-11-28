"""dijkstra-01：迪杰斯特拉讲解视频专属 BGM（2026-11-22）。

    $PY = D:\\Programs\\DevEnvironments\\Anaconda\\anaconda3\\envs\\myenv\\python.exe
    & $PY -I scripts\\compose_bgm.py              # 谱面 → 各轨 MIDI → FluidSynth 渲染 → pedalboard 混音 → public\\bgm\\dijkstra-01.wav，并打印指标
    & $PY -I scripts\\compose_bgm.py --analyze    # 只打印指标（dijkstra-01 与 bright-01 对比）

做法沿用 docs\\BGM试做-20261109\\bright-03（代码写音符 + FluidSynth 2.6.2 + GeneralUser GS SoundFont + pedalboard），
但不是循环曲：段落按这条视频的时间线编。段落边界直接从 src\\dijkstra\\narration.generated.ts + timeline.ts 算出来
（和 src\\base\\timeline.ts / src\\dijkstra\\timeline.ts 的 K 同一套公式），每段整数小节，段内速度微调（约 73–79 BPM）让小节线落在换场上。

D 大调，4/4。配器：三角钢琴（八分音符分解 = 往前走的底）、Slow Strings 弦乐垫（CC11 做渐强渐弱）、原声贝斯（长音 / 二分）、
竖琴（换场处的上行琶音）、大提琴（第 3 轮和"为什么"段的慢线条）、圆号（只在结尾揭晓）。不用鼓、不用人声音色。
所有音符的基频都在 600 Hz 以下（最高 D5）；1–4 kHz 每轨和总线都挖掉一些，给旁白让位。

依赖（都在 docs\\BGM试做-20261109\\bright-03\\deps\\，bright-03 试做时装的）：FluidSynth 2.6.2、GeneralUser-GS.sf2；
pip：pretty_midi、pedalboard、soundfile、scipy；ffmpeg 在 PATH（测响度）。中间文件在 out\\bgm-build\\（可随时重建）。
随机种子固定，重跑输出逐字节相同。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pretty_midi as pm
import soundfile as sf
from pedalboard import (Compressor, HighpassFilter, HighShelfFilter, Limiter, LowpassFilter, LowShelfFilter,
                        Pedalboard, PeakFilter, Reverb)
from scipy.signal import welch

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent                      # 05-最短路径\迪杰斯特拉-视频
ROOT = PROJ.parents[1]                  # 仓库根
DEPS = ROOT / "docs" / "BGM试做-20261109" / "bright-03" / "deps"
FLUID = (DEPS / "fluidsynth" / "fluidsynth-v2.6.2-win10-x64-cpp11" / "bin" / "fluidsynth.exe"
         if sys.platform == "win32" else "fluidsynth")
SF2 = DEPS / "soundfont" / "GeneralUser-GS.sf2"
BUILD = PROJ / "out" / "bgm-build"
OUT_WAV = PROJ / "public" / "bgm" / "dijkstra-01.wav"
BRIGHT01 = PROJ / "public" / "bgm" / "bright-01.wav"
GEN = PROJ / "src" / "dijkstra" / "narration.generated.ts"
TLTS = PROJ / "src" / "dijkstra" / "timeline.ts"

SR = 48000
FPS = 30
TAIL = 4.0  # 渲染时多留的尾巴（秒），之后在片长处截断
RNG = np.random.default_rng(20261122)


# ───────────────────────── 时间线（与 src 里同一算法） ─────────────────────────
def jround(x: float) -> int:  # JS Math.round
    return math.floor(x + 0.5)


def load_timeline() -> dict:
    gen = GEN.read_text(encoding="utf-8")
    clips = {}
    for m in re.finditer(r'\{ id: "([^"]+)", scene: "[^"]*", speak: "([^"]*)", src: "([^"]+)", seconds: [\d.]+, '
                         r'frames: (\d+), onset: ([\d.]+), end: ([\d.]+), segs: (\[.*?\]), subs', gen):
        clips[m.group(1)] = dict(speak=m.group(2), src=m.group(3), frames=int(m.group(4)), onset=float(m.group(5)),
                                 end=float(m.group(6)), segs=json.loads(m.group(7)))
    tl = TLTS.read_text(encoding="utf-8")
    plan = [(i, int(g)) for i, g in re.findall(r'\["(\w+)", (\d+)\]', tl)]
    tail = int(re.search(r"buildTimeline\(CLIPS, PLAN, (\d+)\)", tl).group(1))
    at, end, cur = {}, {}, 0
    for cid, gap in plan:
        c = clips[cid]
        at[cid] = cur + gap
        end[cid] = at[cid] + math.ceil(c["end"] * FPS)
        cur = at[cid] + c["frames"]

    def p(cid: str, sub: str | None = None) -> int:
        c = clips[cid]
        if sub is None:
            return at[cid] + jround(c["onset"] * FPS)
        pos = c["speak"].index(sub)
        acc, t = 0, c["segs"][0]["t"]
        for s in c["segs"]:
            if acc <= pos:
                t = s["t"]
            acc += len(s["text"])
        return at[cid] + jround(t * FPS)

    speech = [(at[i] + jround(clips[i]["onset"] * FPS) - 4, end[i] + 4) for i, _g in plan]
    total = cur + tail
    reveal = p("s11b", "正好")
    # 帧号，和 src\dijkstra\timeline.ts 的 K 一致（只取 BGM 要对齐的那些）
    K = dict(
        handIn=end["s1"] + 14, tilt=at["s3a"] + 6, lift=end["s3b"] + 6, toAlgo=end["s3b"] + 34,
        ruleIn=p("s5"), r1=at["s6a"] - 4, r3=at["s8a"] - 6, r3set=p("s8a", "所以dist"),
        newRoute=p("s8b", "后面发现"), upd=p("s8b", "这就是"), r4=at["s9a"] - 6, stop=p("s9b", "终点"),
        algoOut=end["s9b"] + 6, whyNeg=p("s10c") + 4, backIn=end["s10c"] + 16,
        reveal=reveal, reveal2=reveal + 10, land=reveal + 36, topDown=reveal + 88, endCard=reveal + 106,
        lastSpeechEnd=speech[-1][1], total=total,
    )
    return dict(clips=clips, plan=plan, at=at, end=end, speech=speech, total=total, K=K)


# ───────────────────────── 和声 ─────────────────────────
# bass：贝斯根音（A1–G2）；fifth：贝斯第二音；arp：钢琴分解用的 5 个音（B2–A4）；pad：弦乐垫（G3–F#4）
CH = {
    "D":     dict(bass=38, fifth=45, arp=[50, 57, 62, 64, 66], pad=[57, 62, 66]),
    "A/C#":  dict(bass=37, fifth=45, arp=[49, 57, 61, 64, 69], pad=[57, 61, 64]),
    "Bm7":   dict(bass=35, fifth=42, arp=[47, 54, 57, 62, 66], pad=[57, 62, 66]),
    "Gmaj7": dict(bass=43, fifth=38, arp=[50, 55, 59, 62, 66], pad=[55, 59, 62, 66]),
    "Em7":   dict(bass=40, fifth=47, arp=[52, 55, 59, 62, 67], pad=[55, 59, 62, 64]),
    "F#m7":  dict(bass=42, fifth=37, arp=[54, 57, 61, 64, 69], pad=[57, 61, 64]),
    "A":     dict(bass=33, fifth=40, arp=[45, 52, 57, 61, 64], pad=[57, 61, 64]),
    "Asus4": dict(bass=33, fifth=40, arp=[45, 52, 57, 62, 64], pad=[57, 62, 64]),
    "D/F#":  dict(bass=42, fifth=45, arp=[54, 57, 62, 66, 69], pad=[57, 62, 66]),
}
PCS = {"D": {2, 6, 9}, "A/C#": {9, 1, 4}, "Bm7": {11, 2, 6, 9}, "Gmaj7": {7, 11, 2, 6}, "Em7": {4, 7, 11, 2},
       "F#m7": {6, 9, 1, 4}, "A": {9, 1, 4}, "Asus4": {9, 2, 4}, "D/F#": {2, 6, 9}}
TENSION = {"D": {4}, "A/C#": {11}, "Bm7": {1}, "Gmaj7": {9}, "Em7": {6}, "F#m7": {11}, "A": {11}, "Asus4": {11},
           "D/F#": {4}}

# 音名
A1, B1, D2 = 33, 35, 38
D3, E3, F3s, G3, A3, B3 = 50, 52, 54, 55, 57, 59
C4s, D4, E4, F4s, A4, B4 = 61, 62, 64, 66, 69, 71
C5s, D5 = 73, 74

# 钢琴八分分解：每个八分位弹 arp[] 的第几个音，和力度
P8 = ([0, 2, 3, 4, 1, 3, 2, 3], [50, 36, 41, 39, 45, 36, 40, 35])
P8B = ([0, 3, 2, 4, 1, 4, 3, 2], [50, 37, 40, 40, 45, 37, 40, 35])


@dataclass
class Sec:
    name: str
    t0: float
    t1: float
    bars: list                    # 每小节："Bm7" 或 [("Asus4", 2), ("A", 2)]（拍数）
    piano: list                   # 每小节：'8' 八分分解 / 'q' 四分 / 'h' 二分柱式（分解滚奏）/ 'stop' 只一个和弦 / None
    pvel: list                    # 每小节钢琴力度系数
    bass: list                    # 每小节：'w' 全音符 / 'h' 二分 / None
    pat: tuple = P8
    mel: dict = field(default_factory=dict)    # 小节号 → [(八分位, 音, 时值/八分, 力度)]
    cello: dict = field(default_factory=dict)  # 小节号 → [(拍位, 音, 拍数, 力度)]
    harp: list = field(default_factory=list)   # 小节号：小节第 1 拍上行琶音
    bv: float = 1.0                            # 贝斯力度系数

    @property
    def n(self) -> int:
        return len(self.bars)

    @property
    def beat(self) -> float:
        return (self.t1 - self.t0) / (4 * self.n)

    @property
    def bpm(self) -> float:
        return 60 / self.beat

    def t(self, bar: int, beat: float) -> float:
        return self.t0 + (bar * 4 + beat) * self.beat

    def chords(self, bar: int) -> list[tuple[str, float, float]]:
        """该小节里的和弦：[(名字, 起始拍, 拍数)]"""
        b = self.bars[bar]
        if isinstance(b, str):
            return [(b, 0.0, 4.0)]
        out, pos = [], 0.0
        for name, beats in b:
            out.append((name, pos, float(beats)))
            pos += beats
        return out

    def chord_at(self, bar: int, beat: float) -> str:
        for name, s, d in self.chords(bar):
            if s <= beat < s + d:
                return name
        return self.chords(bar)[-1][0]


def sections(K: dict) -> list[Sec]:
    s = lambda f: K[f] / FPS
    sus = [("Asus4", 2), ("A", 2)]
    return [
        # 1 片头 + 导航：前两小节只有钢琴动机 + 竖琴 + 弦乐渐入（进入感），第 3 小节起钢琴分解铺底
        Sec("片头+导航", 0.0, s("tilt"),
            ["Gmaj7", "A", "D", "A/C#", "Bm7", "Gmaj7", sus],
            piano=[None, None, "8", "8", "8", "8", "8"], pvel=[0, 0, .72, .78, .82, .85, .85],
            bass=[None, None, "w", "w", "w", "w", "w"],
            mel={0: [(0, F4s, 2, 52), (2, A4, 2, 48), (4, D5, 4, 54)],
                 1: [(0, E4, 2, 48), (2, A4, 2, 46), (4, C5s, 4, 52)],
                 2: [(0, D5, 6, 46)]},
            harp=[0]),
        # 2 地图放倒变成图（3D）：弦乐加厚、竖琴在镜头转斜和"图抬起"处各一次；图抬起后的空档里钢琴动机回一下
        Sec("地图→图(3D)", s("tilt"), s("toAlgo"),
            ["Gmaj7", "D/F#", "Em7", sus],
            piano=["8"] * 4, pvel=[.88, .88, .9, .9], bass=["h"] * 4,
            mel={3: [(4, E4, 2, 44), (6, A4, 2, 46)]}, harp=[0]),
        # 3 dist / path 表：稳定的底
        Sec("dist/path 表", s("toAlgo"), s("ruleIn"),
            ["D", "A/C#", "Bm7", "Gmaj7", "Em7", sus],
            piano=["8"] * 6, pvel=[.84] * 6, bass=["h"] * 6, mel={0: [(0, F4s, 6, 44)]}),
        # 4 规则：落到属和弦，接第 1 轮的主和弦
        Sec("规则", s("ruleIn"), s("r1"), ["Gmaj7", "Em7", sus],
            piano=["8"] * 3, pvel=[.84] * 3, bass=["h"] * 3),
        # 5 第 1–2 轮：稳定铺底，最后一小节落在属和弦上
        Sec("第1–2轮", s("r1"), s("r3"),
            ["D", "A/C#", "Bm7", "Gmaj7", "D/F#", "Gmaj7", "Em7", sus],
            piano=["8"] * 8, pvel=[.86] * 8, bass=["h"] * 8),
        # 6 第 3 轮（全片关键）：属和弦"阻碍"到 Bm7，钢琴收成四分、大提琴一级一级往上走（F#→G→B→A→C#→D→E→C#→D），
        #   弦乐渐强；C 的 dist 改成 280 后 Gmaj7 → Asus4/A，"发现更近的就改掉"时解决到 D/F#：竖琴上行、钢琴八分回来
        Sec("第3轮", s("r3"), s("r4"),
            ["Bm7", "Em7", "F#m7", "Gmaj7", sus, "D/F#"],
            piano=["q", "q", "q", "8", "8", "8"], pvel=[.82, .82, .84, .86, .9, .95],
            bass=["w", "w", "w", "h", "h", "h"], pat=P8B,
            cello={0: [(0, F3s, 4, 58)], 1: [(0, G3, 2, 58), (2, B3, 2, 60)], 2: [(0, A3, 2, 60), (2, C4s, 2, 62)],
                   3: [(0, D4, 4, 64)], 4: [(0, E4, 2, 64), (2, C4s, 2, 60)], 5: [(0, D4, 4, 62)]},
            harp=[5]),
        # 7 第 4–5 轮：回到底，最后一小节"终点定下来了，就可以停了"只弹一个和弦，停住
        Sec("第4–5轮", s("r4"), s("algoOut"), ["Bm7", "Gmaj7", sus, "D"],
            piano=["8", "8", "8", "stop"], pvel=[.84, .84, .84, .8], bass=["h", "h", "h", "w"]),
        # 8 为什么（数轴）：思考段，不要分解，钢琴二分柱式轻滚，大提琴长音，弦乐退一点
        Sec("为什么", s("algoOut"), s("backIn"),
            ["Bm7", "Gmaj7", "Em7", "F#m7", "Gmaj7", sus],
            piano=["h"] * 6, pvel=[.7] * 6, bass=["w"] * 6, bv=.8,
            cello={2: [(0, B3, 4, 50)], 3: [(0, A3, 4, 52)], 4: [(0, B3, 4, 54)], 5: [(0, A3, 2, 54), (2, C4s, 2, 56)]}),
        # 9 读路径：分解回来，弦乐一路渐强到揭晓
        Sec("读路径", s("backIn"), s("reveal"), ["D", "A/C#", "Bm7", "Gmaj7"],
            piano=["8"] * 4, pvel=[.8, .84, .88, .92], bass=["h"] * 4, harp=[0]),
    ]


# ───────────────────────── 作曲 ─────────────────────────
TRACKS = {  # 名字: (GM program, 声像 -1..1, 目标电平 dB RMS（有声部分）, 混响发送)
    "piano":   (0,  -0.12, -21.0, 0.26),
    "pmel":    (0,  -0.05, -24.0, 0.34),
    "bass":    (32,  0.00, -22.5, 0.03),
    "strings": (49,  0.00, -25.0, 0.30),
    "cello":   (42,  0.22, -26.0, 0.26),
    "harp":    (46,  0.28, -26.0, 0.36),
    "horn":    (60, -0.20, -27.0, 0.32),
}


def hum_t(t: float, amt: float = 0.008) -> float:
    return max(0.0, t + float(RNG.normal(0, amt / 2)))


def hum_v(v: float, amt: float = 5) -> int:
    return int(np.clip(round(v + RNG.normal(0, amt / 2)), 1, 127))


def env_points(points: list[tuple[float, float]], step: float = 0.05) -> list[tuple[float, int]]:
    """折线包络 → 每 step 秒一个 CC 值（值有变化才写）。"""
    out, last = [], None
    t_end = points[-1][0]
    ts = np.arange(points[0][0], t_end + step, step)
    xs, ys = zip(*points)
    for t in ts:
        v = int(round(float(np.interp(t, xs, ys))))
        if v != last:
            out.append((float(t), v))
            last = v
    return out


def compose(TL: dict) -> tuple[dict[str, pm.Instrument], list[Sec], list[tuple[float, str]], list[tuple[float, int, str]]]:
    K = TL["K"]
    f = lambda k: K[k] / FPS
    ins = {k: pm.Instrument(program=p, name=k) for k, (p, *_r) in TRACKS.items()}
    chord_log: list[tuple[float, str]] = []   # (时刻, 和弦)，给旋律自查用
    mel_log: list[tuple[float, int, str]] = []  # (时刻, 音, 轨)

    def note(track: str, pitch: int, start: float, dur: float, vel: float, human: bool = True) -> None:
        st = hum_t(start) if human else start
        ins[track].notes.append(pm.Note(velocity=hum_v(vel) if human else int(vel), pitch=int(pitch),
                                        start=st, end=st + max(0.05, dur)))

    def cc(track: str, num: int, t: float, v: int) -> None:
        ins[track].control_changes.append(pm.ControlChange(number=num, value=int(np.clip(v, 0, 127)), time=max(0.0, t)))

    def roll(track: str, t: float, pitches: list[int], step: float, vel: float, dur: float, fall: float = 1.5) -> None:
        for j, p_ in enumerate(pitches):
            note(track, p_, t + j * step, dur - j * step, vel - fall * j, human=False)

    secs = sections(K)
    pedal_times: list[float] = []
    for sec in secs:
        for b in range(sec.n):
            for cname, cs, cd in sec.chords(b):
                chord_log.append((sec.t(b, cs), cname))
                pedal_times.append(sec.t(b, cs))
            mode, pv = sec.piano[b], sec.pvel[b]
            # 钢琴
            if mode == "8":
                idx, vels = sec.pat
                for e in range(8):
                    c = CH[sec.chord_at(b, e / 2)]
                    note("piano", c["arp"][idx[e]], sec.t(b, e / 2), sec.beat * 0.55, vels[e] * pv)
            elif mode == "q":
                for q, (k, v) in enumerate(zip([0, 2, 3, 4], [46, 35, 39, 34])):
                    c = CH[sec.chord_at(b, q)]
                    note("piano", c["arp"][k], sec.t(b, q), sec.beat * 0.95, v * pv)
            elif mode == "h":
                for hb, v in ((0, 44), (2, 36)):
                    c = CH[sec.chord_at(b, hb)]
                    for j, p_ in enumerate(c["arp"]):
                        note("piano", p_, sec.t(b, hb) + j * 0.035, sec.beat * 1.9, (v - 2 * j) * pv, human=j == 0)
            elif mode == "stop":
                c = CH[sec.chord_at(b, 0)]
                for j, p_ in enumerate(c["arp"]):
                    note("piano", p_, sec.t(b, 0) + j * 0.04, sec.beat * 3.6, (48 - 2 * j) * pv, human=j == 0)
            # 贝斯
            c0 = CH[sec.chord_at(b, 0)]
            if sec.bass[b] == "w":
                note("bass", c0["bass"], sec.t(b, 0), sec.beat * 3.9, 64 * sec.bv)
            elif sec.bass[b] == "h":
                c2 = CH[sec.chord_at(b, 2)]
                note("bass", c0["bass"], sec.t(b, 0), sec.beat * 1.9, 64 * sec.bv)
                note("bass", c2["fifth"] if c2 is c0 else c2["bass"], sec.t(b, 2), sec.beat * 1.85, 52 * sec.bv)
            # 弦乐垫
            for cname, cs, cd in sec.chords(b):
                for p_ in CH[cname]["pad"]:
                    note("strings", p_, sec.t(b, cs), cd * sec.beat + 0.06, 62, human=False)
            # 旋律（钢琴，单独一轨）
            for pos, p_, d, v in sec.mel.get(b, []):
                note("pmel", p_, sec.t(b, pos / 2), d / 2 * sec.beat * 0.98, v)
                mel_log.append((sec.t(b, pos / 2), p_, "pmel"))
            # 大提琴
            for bp, p_, d, v in sec.cello.get(b, []):
                note("cello", p_, sec.t(b, bp), d * sec.beat + 0.05, v, human=False)
                mel_log.append((sec.t(b, bp), p_, "cello"))
            # 竖琴：小节第 1 拍上行琶音
            if b in sec.harp:
                c = CH[sec.chord_at(b, 0)]
                ps = [c["bass"] + 12] + c["arp"][1:] + [c["arp"][2] + 12]
                roll("harp", sec.t(b, 0) + (0.05 if sec.t0 == 0 else 0), ps, sec.beat / 4, 54, sec.beat * 3.5)

    # 图抬起（lift）时竖琴再来一次（3D 段第 4 小节中间）
    s3d = secs[1]
    lift = f("lift")
    c = CH[s3d.chord_at(3, (lift - s3d.t(3, 0)) / s3d.beat)]
    roll("harp", lift, [c["bass"] + 12] + c["arp"][1:], 0.09, 46, 2.4)

    # ── 揭晓：读路径最后一个 Gmaj7 → Asus4 → A（弱起，1.2 s）→ 图落回地图（land）时解决到 D ──
    t_rev, t_land, t_top = f("reveal"), f("land"), f("topDown")
    half = (t_land - t_rev) / 2
    chord_log += [(t_rev, "Asus4"), (t_rev + half, "A"), (t_land, "D")]
    pedal_times += [t_rev, t_rev + half, t_land]
    for p_ in CH["Asus4"]["arp"][:4]:
        note("piano", p_, t_rev, half, 40, human=False)
    for p_ in CH["A"]["arp"][1:]:
        note("piano", p_, t_rev + half, half, 42, human=False)
    note("bass", A1, t_rev, 2 * half - 0.03, 60)
    for cname, t0 in (("Asus4", t_rev), ("A", t_rev + half)):
        for p_ in CH[cname]["pad"]:
            note("strings", p_, t0, half + 0.06, 66, human=False)
    # 竖琴上行刮奏（A 大三和弦，两个八度），最后一个音落在 land 前
    gl = [45, 49, 52, 57, 61, 64, 69, 73]
    roll("harp", t_rev + 0.08, gl, (t_land - t_rev - 0.12) / len(gl), 44, 1.8, fall=-1.2)
    # 圆号：E3（属）→ F#3（主和弦三音）
    note("horn", E3, t_rev, 2 * half + 0.02, 58, human=False)
    note("horn", F3s, t_land, 3.0, 64, human=False)
    mel_log += [(t_rev + half, E3, "horn"), (t_land, F3s, "horn")]
    # land：D（add9）全奏
    roll("piano", t_land, [D2, D3, A3, D4, E4, F4s], 0.035, 54, 4.6, fall=2.5)
    note("bass", D2, t_land, 3.6, 62)
    for p_ in [D3, A3, D4, F4s]:
        note("strings", p_, t_land, 4.2, 66, human=False)
    roll("harp", t_land + 0.02, [D3, A3, D4, F4s, A4], 0.11, 42, 3.5)
    # 回到正上方（topDown）：钢琴把开头的动机 F#–A–D 再弹一遍，落在主音上
    for k, (p_, v) in enumerate(((F4s, 44), (A4, 40), (D5, 46))):
        note("pmel", p_, t_top + k * 0.42, 2.8 - k * 0.42, v, human=False)
        mel_log.append((t_top + k * 0.42, p_, "pmel"))
    total = K["total"] / FPS

    # ── 踏板：每换一次和弦换一次踏板 ──
    for t in sorted(set(round(x, 4) for x in pedal_times)):
        cc("piano", 64, t - 0.03, 0)
        cc("piano", 64, t + 0.04, 127)
    cc("piano", 64, total + 1.0, 0)

    # ── 弦乐表情（CC11）：渐入、3D 段加厚、第 3 轮渐强到解决、"为什么"退下去、读路径渐强到揭晓、结尾随画面收掉 ──
    r3 = secs[5]
    pts = [(0.0, 0), (2.8, 64), (f("handIn"), 60), (f("tilt"), 70), (f("lift"), 84), (f("toAlgo") + 1.5, 68),
           (f("r1"), 68), (f("r3"), 70), (r3.t(3, 0), 88), (r3.t(5, 0), 104), (f("r4") + 1.5, 74),
           (f("algoOut"), 70), (f("algoOut") + 2.5, 52), (f("backIn") - 2.0, 54), (f("backIn"), 60), (t_rev, 92), (t_land, 112),
           (t_land + 1.2, 102), (t_land + 2.6, 74), (total - 1.6, 30), (total - 0.7, 0)]
    for t, v in env_points(pts):
        cc("strings", 11, t, v)
    for t, v in env_points([(t_rev - 0.05, 34), (t_land, 98), (t_land + 1.4, 84), (t_land + 3.0, 0)]):
        cc("horn", 11, t, v)
    cc("horn", 11, 0.0, 34)

    # 弦乐：同音高首尾相接的音连起来（不重新起音）
    sn = sorted(ins["strings"].notes, key=lambda n: (n.pitch, n.start))
    merged: list[pm.Note] = []
    for n_ in sn:
        if merged and merged[-1].pitch == n_.pitch and n_.start - merged[-1].end < 0.1 and n_.start >= merged[-1].start:
            merged[-1].end = max(merged[-1].end, n_.end)
        else:
            merged.append(n_)
    ins["strings"].notes = merged

    for inst in ins.values():
        inst.notes.sort(key=lambda n_: n_.start)
        inst.control_changes.sort(key=lambda c_: c_.time)
        inst.control_changes.append(pm.ControlChange(number=110, value=0, time=total + TAIL))  # 尾部占位
    return ins, secs, sorted(chord_log), sorted(mel_log)


def check_melody(chord_log: list[tuple[float, str]], mel_log: list[tuple[float, int, str]]) -> list[str]:
    """旋律 / 大提琴 / 圆号的每个音必须是当时和弦的和弦音或允许的张力音。"""
    bad = []
    times = [t for t, _ in chord_log]
    for t, p_, tr in mel_log:
        i = max(0, int(np.searchsorted(times, t + 1e-3, side="right")) - 1)
        cname = chord_log[i][1]
        if p_ % 12 not in PCS[cname] | TENSION[cname]:
            bad.append(f"{t:7.2f}s {tr} 音 {p_} 在 {cname} 上")
    return bad


# ───────────────────────── 渲染 / 混音 ─────────────────────────
def render_stem(name: str, inst: pm.Instrument, length: float) -> np.ndarray:
    mid = BUILD / f"{name}.mid"
    wav = BUILD / "_stem.dry.wav"
    m = pm.PrettyMIDI(resolution=960, initial_tempo=120)
    m.instruments.append(inst)
    m.write(str(mid))
    cmd = [str(FLUID), "-n", "-i", "-q", "-R", "0", "-C", "0", "-g", "0.5", "-r", str(SR),
           "-O", "float", "-T", "wav", "-F", str(wav), str(SF2), str(mid)]
    subprocess.run(cmd, check=True, capture_output=True)
    x, sr = sf.read(str(wav), dtype="float32", always_2d=True)
    assert sr == SR, sr
    need = int(round(length * SR))
    out = np.zeros((need, 2), dtype=np.float32)
    n = min(need, len(x))
    out[:n] = x[:n]
    return out


def active_rms_db(x: np.ndarray) -> float:
    mono = x.mean(axis=1)
    blk = int(0.1 * SR)
    k = len(mono) // blk
    r = np.sqrt((mono[: k * blk].reshape(k, blk) ** 2).mean(axis=1) + 1e-20)
    act = r[r > r.max() * 0.08]
    return 20 * np.log10(np.sqrt((act ** 2).mean()))


STEM_FX = {
    "piano":   [HighpassFilter(80), PeakFilter(300, -1.5, 0.9), PeakFilter(2800, -5.0, 0.8), HighShelfFilter(6000, -2.0, 0.7)],
    "pmel":    [HighpassFilter(150), PeakFilter(2800, -4.0, 0.8), HighShelfFilter(6000, -3.0, 0.7)],
    "bass":    [HighpassFilter(40), LowShelfFilter(90, -1.5, 0.7), LowpassFilter(1800),
                Compressor(threshold_db=-24, ratio=2.5, attack_ms=20, release_ms=200)],
    "strings": [HighpassFilter(120), PeakFilter(2500, -5.0, 0.7), LowpassFilter(6500)],
    "cello":   [HighpassFilter(70), PeakFilter(2500, -4.0, 0.8), LowpassFilter(5000)],
    "harp":    [HighpassFilter(120), PeakFilter(2600, -4.0, 0.8), HighShelfFilter(7000, -2.0, 0.7)],
    "horn":    [HighpassFilter(90), PeakFilter(2500, -4.0, 0.8), LowpassFilter(4500)],
}


def pan(x: np.ndarray, p_: float) -> np.ndarray:
    return x * np.array([min(1.0, 1 - p_), min(1.0, 1 + p_)], dtype=np.float32)


def lufs(path: Path, ss: float | None = None, to: float | None = None) -> tuple[float, float]:
    cmd = ["ffmpeg", "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if to is not None:
        cmd += ["-to", f"{to:.3f}"]
    cmd += ["-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = r.stderr[r.stderr.rfind("Summary:"):]
    i = float(re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", txt).group(1))
    tp = float(re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", txt).group(1))
    return i, tp


def master(mix: np.ndarray, target_lufs: float, total: float) -> np.ndarray:
    """总线：人声频段让位 EQ + 轻压缩 + 响度对齐 + 限幅 + 首尾淡入淡出。"""
    bus = Pedalboard([HighpassFilter(32), LowShelfFilter(110, -1.5, 0.7), PeakFilter(2500, -3.0, 0.6),
                      PeakFilter(1400, -1.5, 0.9), HighShelfFilter(8000, -1.5, 0.7),
                      Compressor(threshold_db=-24, ratio=1.8, attack_ms=40, release_ms=300)])
    y = bus(mix.T.copy(), SR)
    n = y.shape[1]
    t = np.arange(n) / SR
    g = np.ones(n, dtype=np.float32)
    g *= np.clip(t / 0.02, 0, 1)                      # 开头 20 ms
    fo0, fo1 = total - 2.2, total - 0.05             # 结尾：在已经自然衰减的基础上再余弦收到 0
    k = np.clip((t - fo0) / (fo1 - fo0), 0, 1)
    g *= (0.5 + 0.5 * np.cos(np.pi * k)).astype(np.float32)
    y = y * g
    tmp = BUILD / "_loud.wav"
    gain_db = 0.0
    for _ in range(4):
        z = Limiter(threshold_db=-1.6, release_ms=150)(y * 10 ** (gain_db / 20), SR)
        z[:, t >= fo1] = 0.0
        sf.write(str(tmp), z.T, SR, subtype="PCM_16")
        cur, _tp = lufs(tmp)
        if abs(cur - target_lufs) < 0.05:
            break
        gain_db += target_lufs - cur
    return z.T


# ───────────────────────── 指标 ─────────────────────────
def band_share(x: np.ndarray, sr: int) -> dict[str, float]:
    mono = x.mean(axis=1) if x.ndim == 2 else x
    f_, p_ = welch(mono, fs=sr, nperseg=8192)
    tot = p_[(f_ >= 20) & (f_ <= 20000)].sum()
    sh = lambda a, b: float(p_[(f_ >= a) & (f_ < b)].sum() / tot * 100)
    db = lambda a, b: float(10 * np.log10(p_[(f_ >= a) & (f_ < b)].sum() * (f_[1] - f_[0]) + 1e-30))
    return {"<80": sh(20, 80), "80-250": sh(80, 250), "250-1k": sh(250, 1000), "1-4k": sh(1000, 4000),
            ">4k": sh(4000, 20001), "<80_dBFS": db(20, 80), "1-4k_dBFS": db(1000, 4000)}


def report(path: Path, TL: dict | None = None) -> dict:
    x, sr = sf.read(str(path), dtype="float64", always_2d=True)
    i, tp = lufs(path)
    d = np.abs(np.diff(x, axis=0))
    p999 = float(np.percentile(d, 99.9))
    out = dict(file=path.name, dur=round(len(x) / sr, 3), sr=sr, lufs=i, true_peak=tp,
               sample_peak=round(20 * np.log10(np.abs(x).max()), 2), clipped=int((np.abs(x) >= 0.999).sum()),
               dc=[round(float(v), 6) for v in x.mean(axis=0)],
               diff_max_over_p999=round(float(d.max() / p999), 2),
               bands={k: round(v, 1) for k, v in band_share(x, sr).items()},
               first_20ms_peak=round(float(np.abs(x[: int(0.02 * sr)]).max()), 4),
               last_100ms_peak=round(float(np.abs(x[-int(0.1 * sr):]).max()), 5))
    if TL is not None:
        total = TL["total"] / FPS
        env = []
        for a in np.arange(total - 3.0, total, 0.25):
            seg = x[int(a * sr): int((a + 0.25) * sr)]
            env.append(round(20 * np.log10(np.sqrt((seg ** 2).mean()) + 1e-12), 1))
        out["end_3s_rms_dB_per_250ms"] = env
    return out


def section_table(TL: dict, path: Path) -> list[dict]:
    K = TL["K"]
    rows = []
    secs = sections(K)
    bounds = [(s.name, s.t0, s.t1, s.n, s.bpm) for s in secs]
    bounds.append(("揭晓弱起+结尾", K["reveal"] / FPS, K["total"] / FPS, None, None))
    for name, a, b, n, bpm in bounds:
        i, _tp = lufs(path, a, b)
        rows.append(dict(段=name, 起=round(a, 2), 止=round(b, 2), 小节=n, BPM=None if bpm is None else round(bpm, 1),
                         LUFS=i))
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--analyze", action="store_true")
    a = ap.parse_args()
    TL = load_timeline()
    K = TL["K"]
    total = K["total"] / FPS
    if not a.analyze:
        BUILD.mkdir(parents=True, exist_ok=True)
        ins, secs, chord_log, mel_log = compose(TL)
        bad = check_melody(chord_log, mel_log)
        print("旋律 / 大提琴 / 圆号自查：", "全部是和弦音或张力音" if not bad else bad)
        full = pm.PrettyMIDI(resolution=960, initial_tempo=120)
        full.instruments.extend(i for i in ins.values() if i.notes)
        full.write(str(BUILD / "dijkstra-01.mid"))
        length = total + TAIL
        mix = np.zeros((int(round(length * SR)), 2), dtype=np.float32)
        send = np.zeros_like(mix)
        for name, inst in ins.items():
            if not inst.notes:
                continue
            _p, pn, target, snd = TRACKS[name]
            x = render_stem(name, inst, length)
            x = Pedalboard(STEM_FX[name])(x.T.copy(), SR).T
            g = 10 ** ((target - active_rms_db(x)) / 20)
            x = pan(x * g, pn)
            mix += x
            send += x * snd
            print(f"  {name:8s} {len(inst.notes):4d} 音符  增益 {20 * np.log10(g):+.1f} dB")
        verb = Pedalboard([Reverb(room_size=0.62, damping=0.55, wet_level=1.0, dry_level=0.0, width=0.9),
                           HighpassFilter(200), LowpassFilter(5500)])
        mix += verb(send.T.copy(), SR).T
        mix = mix[: int(round(total * SR))]
        target, _ = lufs(BRIGHT01)
        y = master(mix, target, total)
        OUT_WAV.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(OUT_WAV), y, SR, subtype="PCM_16")
        print(f"ok: {OUT_WAV}  ({total:.3f} s = {K['total']} 帧，响度目标 = bright-01 的 {target:.1f} LUFS)")
        print("段落：")
        for s in secs:
            print(f"  {s.name:12s} {s.t0:7.2f}–{s.t1:7.2f} s  {s.n} 小节  {s.bpm:5.1f} BPM")
        print(f"  揭晓弱起     {K['reveal'] / FPS:7.2f}–{K['land'] / FPS:7.2f} s（Asus4→A）；land {K['land'] / FPS:.2f} s 解决到 D；"
              f"topDown {K['topDown'] / FPS:.2f} s 钢琴动机；片尾 {total:.2f} s")
    print(json.dumps(report(BRIGHT01), ensure_ascii=False))
    print(json.dumps(report(OUT_WAV, TL), ensure_ascii=False))
    for r in section_table(TL, OUT_WAV):
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
