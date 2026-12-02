# -*- coding: utf-8 -*-
"""开场钩子：把原片里 [HS, HE) 这一段（片中最抓人的一句）截出来接在原片最前面 → source/raw_hook.mp4；
转写整体后移 H=HE−HS，并把钩子那几句复制一份放到 0–H（追加在句表末尾，fix.json 按新序号写）→ work/transcript_hook.json。
为什么不直接在剪辑表里重复用同一段原片：prep.py captions 按剪辑表找时间时只认第一次出现，正文那一处会丢字幕。
    python3 scripts/hook_raw.py --work 工作目录 HS HE      （工作目录的上一级是项目目录：source/raw.mp4、work/transcript.json）
之后：剪辑表写成 [[0, H], [原来的段 + H …]]，prep.py cut --src source/raw_hook.mp4，captions 用 transcript_hook.json，fix.json 补钩子句的序号；
分镜表开头放一段 hook 版式（0–H），plan 写 caption_skip: [[0, H]]。
"""
import json, os, subprocess, sys
args = sys.argv[1:]
if args[:1] == ["--work"]:
    HERE = os.path.abspath(args[1]); args = args[2:]
else:
    HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
HS, HE = float(args[0]), float(args[1])
H = round(HE - HS, 4)
src, out = os.path.join(PROJ, "source", "raw.mp4"), os.path.join(PROJ, "source", "raw_hook.mp4")
fc = (f"[0:v]trim={HS}:{HE},setpts=PTS-STARTPTS[v0];[0:a]atrim={HS}:{HE},asetpts=PTS-STARTPTS[a0];"
      "[0:v]setpts=PTS-STARTPTS[v1];[0:a]asetpts=PTS-STARTPTS[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                "-c:v", "libx264", "-preset", "medium", "-crf", "14", "-pix_fmt", "yuv420p", "-r", "30",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "320k", out], check=True)
tr = json.load(open(os.path.join(HERE, "transcript.json"), encoding="utf-8"))
ss = tr["sentences"]
hook = []
for s in ss:
    # 转写给字标的时间常比实际发声早一点：起点前 0.15 秒内的字也算进钩子（口播02 漏过一个「短」字）
    cs = [dict(c, s=round(max(0.05, c["s"] - HS), 3), e=round(max(0.1, c["e"] - HS), 3)) for c in s.get("chars", []) if HS - 0.15 <= c["s"] < HE]
    if cs:
        txt = "".join(c["c"] for c in cs)
        hook.append({"id": s["id"] + "_hook", "text": txt, "raw_text": txt, "start": cs[0]["s"], "end": cs[-1]["e"], "chars": cs})
for s in ss:
    s["start"] = round(s["start"] + H, 3); s["end"] = round(s["end"] + H, 3)
    for c in s.get("chars", []):
        c["s"] = round(c["s"] + H, 3); c["e"] = round(c["e"] + H, 3)
n0 = len(ss)
ss.extend(hook)
tr["_hook"] = {"HS": HS, "HE": HE, "H": H, "hook_ids": list(range(n0, len(ss)))}
json.dump(tr, open(os.path.join(HERE, "transcript_hook.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ok", out, "H=%.3f" % H, "钩子句序号", tr["_hook"]["hook_ids"], [h["text"] for h in hook])
