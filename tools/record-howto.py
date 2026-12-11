import base64, os, shutil, subprocess, sys
from playwright.sync_api import sync_playwright

ROOT = "/home/claude/the-art-of-resignation"
FD = "/home/claude/vid/node_modules/@fontsource/ibm-plex-sans-kr/files"
def b64(f): return base64.b64encode(open(f"{FD}/{f}", "rb").read()).decode()
FONT_CSS = "".join(
    f"@font-face{{font-family:'IBM Plex Sans KR';font-weight:{w};font-style:normal;src:url(data:font/woff2;base64,{b64(f'ibm-plex-sans-kr-{sub}-{w}-normal.woff2')}) format('woff2');unicode-range:{rng}}}"
    for w in (400, 600) for sub, rng in (("korean", "U+AC00-D7A3,U+1100-11FF,U+3130-318F,U+3000-303F"), ("latin", "U+0000-00FF,U+2000-206F,U+2190-21FF")))

OVERLAY_CSS = """
#vc{position:fixed;left:0;top:0;width:24px;height:24px;z-index:99999;pointer-events:none;transform:translate(-3px,-2px);filter:drop-shadow(0 2px 3px rgba(0,0,0,.25))}
#vr{position:fixed;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:2px solid #b3261e;z-index:99998;pointer-events:none;opacity:0}
#vcap{position:fixed;left:50%;transform:translateX(-50%);bottom:VB;z-index:99997;pointer-events:none;display:flex;align-items:center;gap:12px;max-width:calc(100% - 32px);padding:12px 20px 12px 12px;border-radius:999px;background:#1c1c1c;color:#fcfbf8;font:600 VFpx/1.35 'IBM Plex Sans KR',sans-serif;letter-spacing:-.3px;box-shadow:0 10px 30px rgba(0,0,0,.25);word-break:keep-all;transition:opacity .2s}
#vcap b{flex:none;width:VNpx;height:VNpx;border-radius:50%;background:#fcfbf8;color:#1c1c1c;display:inline-flex;align-items:center;justify-content:center;font-size:VSpx}
#vcap.off{opacity:0}
#vhl{position:fixed;z-index:99996;pointer-events:none;border:2.5px solid #b3261e;border-radius:14px;box-shadow:0 0 0 6px rgba(179,38,30,.12);opacity:0}
#vcard{position:fixed;inset:0;z-index:100000;background:#f7f4ed;color:#1c1c1c;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:14px;font-family:'IBM Plex Sans KR',sans-serif;word-break:keep-all;padding:32px}
#vcard .w{font-size:VWpx;font-weight:600;letter-spacing:-.5px;color:#5f5f5d}
#vcard h1{margin:0;font-size:VHpx;font-weight:600;letter-spacing:-1.5px;line-height:1.15}
#vcard p{margin:0;font-size:VPpx;color:#5f5f5d;line-height:1.5}
#vcard .url{margin-top:10px;padding:10px 18px;border-radius:8px;background:#1c1c1c;color:#fcfbf8;font-size:VUpx;font-weight:600;white-space:nowrap}
"""
CURSOR = '<svg viewBox="0 0 24 24" width="24" height="24"><path d="M3 2l7.5 19 2.6-7.6L21 10.8z" fill="#1c1c1c" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>'

class Rec:
    def __init__(self, page, outdir, mode):
        self.p, self.dir, self.mode = page, outdir, mode
        self.items, self.n = [], 0
        self.cx, self.cy = 200, 200
        shutil.rmtree(outdir, ignore_errors=True); os.makedirs(outdir)
    def setup(self):
        land = self.mode == "land"
        css = OVERLAY_CSS
        for k, v in {"VB": "28px" if land else "24px", "VF": "21" if land else "17", "VN": "32" if land else "28", "VS": "15" if land else "13",
                     "VW": "20" if land else "17", "VH": "54" if land else "38", "VP": "21" if land else "17", "VU": "21" if land else "14"}.items():
            css = css.replace(k, v)
        self.p.add_style_tag(content=FONT_CSS + css)
        self.p.evaluate("""c => { for (const [id, h] of [['vc', c], ['vr', ''], ['vcap', '<b></b><span></span>'], ['vhl', ''], ['vcard', '']]) { const d = document.createElement('div'); d.id = id; d.innerHTML = h; document.body.appendChild(d); } document.getElementById('vcap').classList.add('off'); document.getElementById('vcard').style.display = 'none'; }""", CURSOR)
        self.p.evaluate("document.fonts.ready")
        self.p.wait_for_timeout(400)
        self.cur(self.cx, self.cy)
    def shot(self, dur):
        self.n += 1
        f = f"{self.dir}/f{self.n:05d}.jpg"
        self.p.screenshot(path=f, type="jpeg", quality=92)
        self.items.append((f, dur))
    def hold(self, s): self.p.wait_for_timeout(60); self.shot(s)
    def cur(self, x, y):
        self.cx, self.cy = x, y
        self.p.evaluate("([x,y]) => { const c = document.getElementById('vc'); c.style.left = x + 'px'; c.style.top = y + 'px'; }", [x, y])
    def move(self, x, y, frames=14):
        x0, y0 = self.cx, self.cy
        for i in range(1, frames + 1):
            t = i / frames; e = 1 - (1 - t) ** 3
            self.cur(x0 + (x - x0) * e, y0 + (y - y0) * e); self.shot(1 / 30)
    def box(self, sel):
        el = self.p.locator(sel).first
        return el.bounding_box()
    def to(self, sel, dx=0.5, dy=0.5, frames=14):
        b = self.box(sel); self.move(b["x"] + b["width"] * dx, b["y"] + b["height"] * dy, frames)
    def ripple(self):
        for i in range(6):
            s = 0.4 + i * 0.15; o = 0.9 - i * 0.15
            self.p.evaluate("([x,y,s,o]) => { const r = document.getElementById('vr'); r.style.left = x + 'px'; r.style.top = y + 'px'; r.style.transform = 'scale(' + s + ')'; r.style.opacity = o; }", [self.cx, self.cy, s, o])
            self.shot(1 / 30)
        self.p.evaluate("document.getElementById('vr').style.opacity = 0")
    def click(self, sel, dx=0.5, dy=0.5, hold=0.35):
        self.to(sel, dx, dy); self.ripple(); self.p.locator(sel).first.click(); self.p.wait_for_timeout(120); self.shot(hold)
    def type(self, text, per=0.07):
        for ch in text:
            self.p.keyboard.type(ch); self.p.wait_for_timeout(15); self.shot(per)
    def cap(self, n, text):
        self.p.evaluate("([n,t]) => { const c = document.getElementById('vcap'); c.querySelector('b').textContent = n; c.querySelector('span').textContent = t; c.classList.remove('off'); }", [str(n), text])
        self.p.wait_for_timeout(220)
    def cap_off(self): self.p.evaluate("document.getElementById('vcap').classList.add('off')"); self.p.wait_for_timeout(220)
    def hl(self, sel, pad=8):
        b = self.box(sel)
        self.p.evaluate("([x,y,w,h]) => { const d = document.getElementById('vhl'); Object.assign(d.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px', opacity: 1 }); }", [b["x"] - pad, b["y"] - pad, b["width"] + pad * 2, b["height"] + pad * 2])
    def hl_off(self): self.p.evaluate("document.getElementById('vhl').style.opacity = 0")
    def scroll(self, target_y, frames=18, container=None):
        js_get = f"document.querySelector('{container}').scrollTop" if container else "window.scrollY"
        y0 = self.p.evaluate(js_get)
        for i in range(1, frames + 1):
            t = i / frames; e = t * t * (3 - 2 * t); y = y0 + (target_y - y0) * e
            if container: self.p.evaluate(f"y => document.querySelector('{container}').scrollTop = y", y)
            else: self.p.evaluate("y => window.scrollTo(0, y)", y)
            self.shot(1 / 30)
    def scroll_to(self, sel, offset=80, frames=18, container=None):
        if container:
            y = self.p.evaluate(f"([s,c]) => {{ const C = document.querySelector(c), e = document.querySelector(s); return C.scrollTop + e.getBoundingClientRect().top - C.getBoundingClientRect().top }}", [sel, container])
        else:
            y = self.p.evaluate("s => window.scrollY + document.querySelector(s).getBoundingClientRect().top", sel)
        self.scroll(max(0, y - offset), frames, container)
    def card(self, wm, title, sub, url=None, dur=2.2):
        self.p.evaluate("([w,t,s,u]) => { const c = document.getElementById('vcard'); c.innerHTML = '<div class=w>' + w + '</div><h1>' + t + '</h1><p>' + s + '</p>' + (u ? '<div class=url>' + u + '</div>' : ''); c.style.display = 'flex'; }", [wm, title, sub, url])
        self.p.wait_for_timeout(150); self.shot(dur)
        self.p.evaluate("document.getElementById('vcard').style.display = 'none'")
    def encode(self, out):
        lst = f"{self.dir}/list.txt"
        with open(lst, "w") as fh:
            for f, d in self.items: fh.write(f"file '{f}'\nduration {d:.4f}\n")
            fh.write(f"file '{self.items[-1][0]}'\n")
        tmp = out[:-4] + ".tmp.mp4"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-movflags", "+faststart", tmp])
        if r.returncode == 0: os.replace(tmp, out)
        return sum(d for _, d in self.items)

def ctx_for(b, mode):
    if mode == "land": return b.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=1.2, color_scheme="light")
    return b.new_context(viewport={"width": 432, "height": 768}, device_scale_factor=2.5, color_scheme="light", is_mobile=True, has_touch=True)

URL = "the-art-of-work.vercel.app"

def toesa(r, mode):
    p = r.p; land = mode == "land"
    r.card("퇴사의 정석", "사용법", "받을 돈과 할 일을 한 번에 확인해요")
    r.scroll_to("#tool", 76 if land else 68, 20); r.hold(0.3)
    r.cap(1, "날짜는 숫자만 적으면 돼요")
    r.click("#leave", 0.3, hold=0.2); p.wait_for_timeout(80); r.type("20261231", 0.09); r.hold(0.8)
    r.cap(2, "여러 회사를 다녔다면 이전 회사를 더해요")
    r.click("#addPrev", 0.3)
    r.click("[data-p='0'][data-k='s']", 0.4, hold=0.15); p.wait_for_timeout(80); r.type("20230302", 0.07)
    r.click("[data-p='0'][data-k='e']", 0.4, hold=0.15); p.wait_for_timeout(80); r.type("20251231", 0.07); r.hold(0.8)
    r.scroll_to("#m3", 200 if not land else 330, 16)
    r.cap(3, "최근 3개월 급여를 적어요")
    r.click("#m3", 0.7, hold=0.2); p.wait_for_timeout(80); r.type("3500000"); r.hold(0.5)
    r.cap(4, "남은 연차를 적으면 연차수당도 계산해요")
    r.click("#annual", 0.7, hold=0.2); p.wait_for_timeout(80); r.type("5", 0.1); r.hold(0.8)
    r.scroll_to(".seg", 160 if not land else 420, 14)
    r.cap(5, "퇴사 사유를 골라요")
    r.click(".seg button[data-r=contract]"); r.hold(0.6)
    r.scroll_to(".out", 64 if not land else 76, 22)
    r.cap(6, "받을 돈과 받는 기간이 바로 나와요")
    r.hl("#p-money .blk"); r.hold(2.0)
    r.scroll_to("#p-money .tip", 160 if not land else 420, 16)
    r.hl("#p-money .tip", 6); r.hold(2.2); r.hl_off()
    r.scroll_to(".out", 64 if not land else 76, 14)
    r.cap(7, "일정 탭에서 할 일을 날짜로 봐요")
    r.click("#t-sched"); r.hold(2.2)
    r.cap(8, "더 챙길 것에서 놓친 혜택을 찾아요")
    r.click("#t-more"); r.hold(2.4)
    r.cap_off(); r.move(r.cx + 40, r.cy + 60, 8)
    r.card("퇴사의 정석", "지금 바로 써 보세요", "입력한 내용은 내 기기에만 저장돼요", URL, 2.6)

def handover(r, mode):
    p = r.p; land = mode == "land"
    r.card("인수인계의 정석", "사용법", "가이드대로 적으면 인수인계서가 완성돼요")
    r.hold(0.3)
    r.cap(1, "상황을 고르면 항목이 맞춰져요")
    r.click(".seg button[data-v='육아휴직']"); r.hold(0.7)
    r.click(".seg button[data-v='퇴사']"); r.hold(0.3)
    r.scroll_to("details.task", 72 if land else 64, 20)
    r.cap(2, "업무마다 누가 무엇을 하는지 적어요")
    r.scroll_to("[data-act=addStep]", 360 if land else 300, 14)
    r.click("[data-act=addStep]", 0.3)
    who = "details.task .row:last-of-type input[list=owners]"
    what = "details.task .steps .row:last-child input:not([list])"
    r.click("details.task .steps .row:last-child input[list=owners]"); p.keyboard.press("Control+A"); r.type("이수민", 0.09)
    r.click(what); r.type("정산 결과를 팀 채널에 공유해요", 0.05); r.hold(0.4)
    if land:
        r.scroll_to("#doc .fig", 90, 22, ".preview")
        r.cap(3, "적는 대로 흐름도가 그려져요"); r.hl("#doc .fig"); r.hold(2.6); r.hl_off()
        r.scroll(0, 16, ".preview")
        r.cap(4, "빠진 곳은 넘기기 전에 점검해 줘요"); r.hl("#checks"); r.hold(2.4); r.hl_off()
    else:
        r.scroll_to("#pvToggle", 180, 26)
        r.cap(3, "미리보기를 펼쳐 완성본을 봐요")
        r.click("#pvToggle", 0.85); r.hold(0.4)
        r.scroll_to("#checks", 70, 16)
        r.cap(4, "빠진 곳은 넘기기 전에 점검해 줘요"); r.hl("#checks"); r.hold(2.2); r.hl_off()
        r.scroll_to("#doc .fig", 90, 26)
        r.cap(5, "적는 대로 흐름도가 그려져요"); r.hl("#doc .fig"); r.hold(2.4); r.hl_off()
    n = 5 if land else 6
    r.cap(n, "노션으로 내보내고, 노션 메모도 가져와요")
    r.click("#ioOpen"); r.hold(1.6)
    r.click("[data-tab=import]"); r.hold(1.6)
    r.click("[data-close]", hold=0.3)
    r.cap(n + 1, "PDF로 저장해 바로 넘겨요")
    r.to("#print"); r.ripple(); r.hold(1.2)
    r.cap_off()
    r.card("인수인계의 정석", "다음 사람이 헤매지 않게", "퇴사 · 육아휴직 · 부서 이동 · 장기 휴가", URL + "/handover.html", 2.6)

if __name__ == "__main__":
    which = sys.argv[1:] or ["toesa-land", "toesa-vert", "handover-land", "handover-vert"]
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for w in which:
            name, mode = w.split("-")
            ctx = ctx_for(b, mode); pg = ctx.new_page()
            pg.goto(f"file://{ROOT}/{'index' if name == 'toesa' else 'handover'}.html"); pg.wait_for_timeout(300)
            r = Rec(pg, f"/home/claude/vid/frames-{w}", mode); r.setup()
            (toesa if name == "toesa" else handover)(r, mode)
            dur = r.encode(f"/home/claude/vid/{name}-{'web' if mode == 'land' else 'phone'}.mp4")
            print(w, len(r.items), "frames", round(dur, 1), "s"); ctx.close()
        b.close()
