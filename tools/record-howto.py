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
#vcap{position:fixed;left:50%;transform:translateX(-50%);bottom:VB;z-index:99997;pointer-events:none;display:flex;align-items:center;gap:12px;width:max-content;max-width:calc(100vw - 24px);box-sizing:border-box;padding:12px 20px 12px 12px;border-radius:22px;background:#1c1c1c;color:#fcfbf8;font:600 VFpx/1.35 'IBM Plex Sans KR',sans-serif;letter-spacing:-.3px;box-shadow:0 10px 30px rgba(0,0,0,.25);word-break:keep-all;transition:opacity .2s}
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
        for k, v in {"VB": "22px" if land else "22px", "VF": "22" if land else "19", "VN": "32" if land else "30", "VS": "16" if land else "15",
                     "VW": "20" if land else "18", "VH": "50" if land else "40", "VP": "21" if land else "18", "VU": "20" if land else "16"}.items():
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
    def drag(self, sel, tx, ty, frames=22):
        b = self.box(sel); x0, y0 = b["x"] + b["width"] / 2, b["y"] + b["height"] / 2
        self.move(x0, y0); self.ripple()
        self.p.mouse.move(x0, y0); self.p.mouse.down()
        for i in range(1, frames + 1):
            t = i / frames; e = t * t * (3 - 2 * t); x, y = x0 + (tx - x0) * e, y0 + (ty - y0) * e
            self.p.mouse.move(x, y); self.cur(x, y); self.shot(1 / 30)
        self.p.mouse.up(); self.p.wait_for_timeout(200); self.shot(0.5)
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

FP = "/home/claude/vid/node_modules/flatpickr/dist"
PD = "/home/claude/vid/node_modules/pretendard/dist/web/variable"
def routes(c):
    def pd(route):
        u = route.request.url
        if u.endswith(".css"): route.fulfill(path=f"{PD}/pretendardvariable-dynamic-subset.css", content_type="text/css")
        else: route.fulfill(path=f"{PD}/woff2-dynamic-subset/" + u.rsplit("/", 1)[1], content_type="font/woff2")
    c.route("https://cdn.jsdelivr.net/**", pd)
    for n, f, t in [("flatpickr.min.css", "flatpickr.min.css", "text/css"), ("flatpickr.min.js", "flatpickr.min.js", "application/javascript"), ("l10n/ko.min.js", "l10n/ko.js", "application/javascript")]:
        def mk(f, t):
            def h(route): route.fulfill(path=f"{FP}/{f}", content_type=t)
            return h
        c.route(f"https://cdnjs.cloudflare.com/ajax/libs/flatpickr/4.6.13/{n}", mk(f, t))
    c.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(body="", content_type="text/css"))
    return c

def ctx_for(b, mode):
    # 글씨가 크게 보이도록 화면을 좁게 잡고 배율을 키워 1920x1080 / 1080x1920으로 찍어요
    if mode == "land": return routes(b.new_context(viewport={"width": 1088, "height": 612}, device_scale_factor=1920 / 1088, color_scheme="light"))
    return routes(b.new_context(viewport={"width": 360, "height": 640}, device_scale_factor=3, color_scheme="light", is_mobile=True, has_touch=True))

URL = "the-art-of-work.vercel.app"

def toesa(r, mode):
    p = r.p; land = mode == "land"
    r.card("퇴사의 정석", "사용법", "받을 돈과 할 일을 한 번에 확인해요")
    r.scroll_to("#tool", 64, 20); r.hold(0.3)
    r.cap(1, "날짜는 숫자 8자리만 적어요")
    r.click("#join", 0.3, hold=0.15); r.type("20240304", 0.07)
    r.click("#leave", 0.3, hold=0.15); r.type("20261231", 0.07)
    r.click("#age", 0.5, hold=0.15); r.type("29", 0.1); r.hold(0.5)
    r.scroll_to("#m1", 150 if land else 140, 14)
    r.cap(2, "급여가 매달 같으면 첫 칸만 적어요")
    r.click("#m1", 0.7, hold=0.15); r.type("3200000", 0.07); r.hold(0.5)
    r.scroll_to(".seg", 150 if land else 170, 12)
    r.cap(3, "퇴사 사유를 골라요")
    r.click(".seg button[data-r=advised]"); r.hold(0.6)
    r.cap(4, "상여금·남은 연차·이전 회사는 펼쳐서 적어요")
    r.click("#more summary", 0.2); r.hold(0.4)
    r.click("#annual", 0.7, hold=0.15); r.type("5", 0.1); r.hold(0.6)
    r.scroll_to(".out", 64, 22)
    r.cap(5, "받을 돈과 받는 기간이 바로 나와요")
    r.hl("#p-money .blk"); r.hold(2.2); r.hl_off()
    r.cap(6, "일정 탭에서 할 일을 날짜로 봐요")
    r.click("#t-sched"); r.hold(2.0)
    r.cap(7, "서류·반납 탭에서 챙길 것을 체크해요")
    r.click("#t-docs"); r.hold(0.6)
    r.click("#p-docs .dc input >> nth=0"); r.hold(0.4)
    r.to("#p-docs .dc .lk a"); r.hl("#p-docs .dc .lk", 6); r.hold(1.6); r.hl_off()
    r.scroll_to("#p-docs .rt", 140 if land else 120, 22)
    r.cap(8, "반납할 물건도 빼고 더해서 맞춰요")
    r.click("#p-docs .rt .rx >> nth=-1"); r.hold(0.4)
    r.scroll_to(".radd", 260 if land else 220, 10)
    r.click("#retIn", 0.3, hold=0.15); r.type("차량 키", 0.1); r.click("#retAdd"); r.hold(1.0)
    r.cap_off(); r.move(r.cx + 40, r.cy - 60, 8)
    r.card("퇴사의 정석", "지금 바로 써 보세요", "입력한 내용은 내 기기에만 저장돼요", URL, 2.6)

def handover(r, mode):
    p = r.p; land = mode == "land"
    r.card("인수인계의 정석", "사용법", "다섯 단계를 따라 적으면 인수인계서가 완성돼요")
    if not land: r.scroll_to(".start", 40, 18)
    r.cap(1, "상황을 고르고 시작 방법을 골라요")
    r.click(".opt[data-v='육아휴직']"); r.hold(0.6)
    if not land: r.scroll_to("[data-act=example]", 300, 14)
    r.click("[data-act=example]"); r.hold(0.6)
    r.cap(2, "위 막대로 지금 몇 단계인지 보여요")
    r.hl(".stepnav", 6); r.hold(1.6); r.hl_off()
    r.click(".stepnav [data-v='2']"); r.hold(0.5)
    r.cap(3, "업무를 펼쳐 누가 무엇을 하는지 적어요")
    if not land: r.scroll_to("details.task", 80, 16)
    r.click("details.task >> nth=0 >> summary", 0.3); r.hold(0.4)
    r.scroll_to("details.task[open] [data-act=addStep]", 320 if land else 300, 18)
    r.click("details.task[open] [data-act=addStep]", 0.3)
    r.click("details.task[open] .steps .row:last-child input[list=owners]"); p.keyboard.press("Control+A"); r.type("이수민", 0.09)
    r.click("details.task[open] .steps .row:last-child input[data-k$='.what']"); r.type("정산 결과를 공유해요", 0.06); r.hold(0.5)
    if land:
        r.scroll_to("#doc [data-s='task-1'] .fig", 70, 22, ".preview")
        r.cap(4, "흐름도 상자를 끌면 담당이 바뀌어요")
        lanes = p.evaluate("() => { const s = document.querySelector(\"#doc svg.flow[data-ti='0']\"), r = s.getBoundingClientRect(), vb = s.viewBox.baseVal, cw = +s.dataset.cw; return [r.left, r.top, r.width / vb.width, cw] }")
        b = r.box("#doc svg.flow[data-ti='0'] .fb >> nth=0")
        r.drag("#doc svg.flow[data-ti='0'] .fb >> nth=0", lanes[0] + lanes[3] * 1.5 * lanes[2], b["y"] + b["height"] / 2)
        r.hold(1.2)
        r.cap(5, "상자를 누르면 바로 고칠 수 있어요")
        r.click("#doc svg.flow[data-ti='0'] .fb >> nth=1"); r.hold(1.6)
        r.click(".fpop .fp-x"); r.hold(0.3)
        r.scroll_to("#doc .vfig", 70, 22, ".preview")
        r.cap(6, "일정표와 확인표도 자동으로 만들어져요"); r.hl("#doc .vfig", 4); r.hold(2.2); r.hl_off()
        n = 7
    else:
        r.scroll_to("#pvToggle", 200, 26)
        r.cap(4, "미리보기를 펼쳐 완성본을 봐요")
        r.click("#pvToggle", 0.85); r.hold(0.4)
        r.scroll_to("#doc .vfig", 70, 26)
        r.cap(5, "일정표와 흐름도가 자동으로 만들어져요"); r.hl("#doc .vfig", 4); r.hold(1.8); r.hl_off()
        r.scroll_to("#doc .fig", 70, 26); r.hl("#doc .fig", 4); r.hold(1.8); r.hl_off()
        r.scroll(0, 26)
        n = 6
    r.cap(n, "노션으로 내보내면 흐름도와 표도 같이 가요")
    r.click("#ioOpen"); r.hold(2.0)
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
            pg.goto(f"file://{ROOT}/{'index' if name == 'toesa' else 'handover'}.html"); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(500)
            r = Rec(pg, f"/home/claude/vid/frames-{w}", mode); r.setup()
            (toesa if name == "toesa" else handover)(r, mode)
            dur = r.encode(f"/home/claude/vid/{name}-{'web' if mode == 'land' else 'phone'}.mp4")
            print(w, len(r.items), "frames", round(dur, 1), "s"); ctx.close()
        b.close()
