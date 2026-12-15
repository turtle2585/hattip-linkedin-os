"""Capture readable screenshots of web pages at phone width, high density, cropped to one element.

usage: python3 capture.py jobs.json [--width 300] [--dpr 4]
jobs.json: [{"id": "018", "url": "https://...", "sel": "h1"},
            {"id": "097", "url": "https://...", "text": "Cigna", "mark": "exact sentence to highlight in yellow"}]
  sel   CSS selector of the element to crop to (default h1)
  text  instead of sel: crop to the block containing this text
  mark  optional exact text to highlight in yellow before capture
  pad / above / below  extra pixels around the crop
writes cap/<id>.png (cropped) and cap/<id>_full.png (viewport, for checking)
needs: pip install playwright && python3 -m playwright install chromium
Do not get around bot checks or login walls: report them and use another source.
Narrower width = bigger text. 260-300 works for headlines; if the page overflows sideways, go back to 390.
"""
import asyncio, sys, json, os, argparse
from playwright.async_api import async_playwright
ap = argparse.ArgumentParser(); ap.add_argument('jobs'); ap.add_argument('--width', type=int, default=300); ap.add_argument('--dpr', type=int, default=4)
a = ap.parse_args(); JOBS = json.load(open(a.jobs)); os.makedirs('cap', exist_ok=True)
HIDE = """()=>{for(const el of document.querySelectorAll('body *')){const s=getComputedStyle(el);
 if((s.position==='fixed'||s.position==='sticky')&&el.offsetHeight<window.innerHeight*0.9) el.style.setProperty('display','none','important')}
 for(const el of document.querySelectorAll('[id*=cookie i],[class*=cookie i],[id*=consent i],[class*=consent i],[id*=onetrust i]')) el.style.setProperty('display','none','important')}"""
MARK = """(t)=>{const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const i=n.nodeValue.indexOf(t);
 if(i>=0){const r=document.createRange();r.setStart(n,i);r.setEnd(n,i+t.length);const m=document.createElement('mark');
 m.style.background='#FFE45C';m.style.color='inherit';r.surroundContents(m);return true}}return false}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={'width': a.width, 'height': 800}, device_scale_factor=a.dpr, is_mobile=True, has_touch=True,
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1')
        for j in JOBS:
            pg = await ctx.new_page()
            try:
                await pg.goto(j['url'], wait_until='domcontentloaded', timeout=40000); await pg.wait_for_timeout(3500)
                await pg.evaluate(HIDE)
                if j.get('mark') and not await pg.evaluate(MARK, j['mark']): print(j['id'], 'highlight text not found')
                if j.get('text'):
                    h = await (pg.get_by_text(j['text'], exact=False).first).element_handle()
                    h = await h.evaluate_handle("e=>{while(e&&getComputedStyle(e).display==='inline')e=e.parentElement;return e}")
                else:
                    h = await pg.query_selector(j.get('sel', 'h1'))
                await h.scroll_into_view_if_needed(); await pg.wait_for_timeout(500); await pg.evaluate(HIDE)
                bb = await h.bounding_box(); pad = j.get('pad', 14)
                clip = {'x': max(0, bb['x'] - pad), 'y': max(0, bb['y'] - pad - j.get('above', 0)),
                        'width': min(a.width, bb['width'] + 2 * pad), 'height': bb['height'] + 2 * pad + j.get('above', 0) + j.get('below', 0)}
                await pg.screenshot(path=f"cap/{j['id']}.png", clip=clip); await pg.screenshot(path=f"cap/{j['id']}_full.png")
                print(j['id'], 'ok')
            except Exception as e: print(j['id'], 'ERR', str(e)[:150])
            await pg.close()
        await b.close()
asyncio.run(main())
