"""Check delivered source hashes and capture README/guide layouts in a real browser."""
import hashlib
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
import json
from pathlib import Path
from functools import partial
from threading import Thread

import markdown
from playwright.sync_api import sync_playwright
import yaml

ROOT=Path(__file__).resolve().parent


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main(**kwargs):
    root=Path(kwargs.get('root',ROOT))
    qa=root/'presentation/qa'
    qa.mkdir(exist_ok=True)
    ddict_files=[]
    indices=[root/'output/main/plates.yaml']
    indices.extend(sorted((root/'parts').glob('*/plates.yaml')))
    for index in indices:
        data=yaml.safe_load(index.read_text(encoding='utf-8'))
        proof={item['file']:item for item in data.get('slice_validation',[])}
        for volume in data['files']:
            digest=sha(index.parent/volume['file'])
            assert digest==volume['sha256'],f'Changed 3MF: {index}'
            assert proof[volume['file']]['sha256']==digest,f'Stale slice proof: {index}'
            assert len(proof[volume['file']]['plates'])==len(volume['plates'])
            for plate in volume['plates']:
                for source,digest in zip(plate['source_stls'],plate['source_sha256']):
                    assert sha(root/source)==digest,f'Stale production source: {source}'
            ddict_files.append({'path':(index.parent/volume['file']).relative_to(root).as_posix(),
                'sha256':volume['sha256'],'sliced_plates':len(volume['plates'])})
    catalogue=yaml.safe_load((root/'output/main/plates.yaml').read_text(encoding='utf-8'))
    expected=len(list((root/'config/part_details').glob('*/working.yaml')))+len(catalogue['files'])
    assert len(ddict_files)==expected
    for asset in json.loads((root/'source_file/presentation/provenance.json').read_text()):
        assert sha(root/'source_file/presentation'/asset['file'])==asset.get('asset_sha256',asset['source_sha256'])
    report={'status':'PASS','delivered_3mf_files':ddict_files,'browser':[]}
    # Render Markdown as GitHub-style prose without a network dependency.
    css='''body{font:16px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#20252a;margin:0;background:white}
    main{max-width:960px;margin:32px auto;padding:0 24px;overflow-wrap:anywhere}img{max-width:100%;height:auto}h1{line-height:1.25}
    h1,h2{border-bottom:1px solid #d0d7de;padding-bottom:.3em}a{color:#0969da}table{display:block;overflow:auto;border-collapse:collapse;max-width:100%}
    td,th{border:1px solid #d0d7de;padding:6px 13px}th{white-space:nowrap}tr:nth-child(2n){background:#f6f8fa}pre{overflow:auto;background:#f6f8fa;padding:16px}code{font-size:85%}
    details{margin:20px 0}summary{cursor:pointer}'''
    records=json.loads((root/'presentation/catalogue.json').read_text())
    part=records[8]['id']
    previews=[('readme',root/'README.md','../../'),('part',root/'parts'/part/'README.md',f'../../parts/{part}/')]
    for name,token in (('kit','_track_kit_'),('tall_rail','_34d5_mm_depth'),('end_stop','_rail_end_'),('corner','_corner_version_1_'),
        ('upturn','_rail_turn_up_4_width_200_mm_diameter_90_degree'),
        ('long_rail','_4_width_15_height_filament_reel_64_mm_track_spacing_34d5_mm_depth')):
        match=next((item for item in records if token in item['id']),None)
        if match:
            part_id=match['id']
            previews.append((name,root/'parts'/part_id/'README.md',f'../../parts/{part_id}/'))
    for name,path,base in previews:
        html=markdown.markdown(path.read_text(encoding='utf-8'),extensions=['tables','fenced_code'])
        (qa/(name+'_preview.html')).write_text('<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<base href="{base}"><style>{css}</style></head><body><main>{html}</main></body></html>',encoding='utf-8')
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    class CatalogueServer(ThreadingHTTPServer):
        request_queue_size=128
    server=CatalogueServer(('127.0.0.1',0),partial(QuietHandler,directory=str(root)))
    thread=Thread(target=server.serve_forever,daemon=True)
    thread.start()
    base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch(channel='msedge',headless=True)
            for label,width,height in [('desktop',1440,1000),('mobile',390,844)]:
                page=browser.new_page(viewport={'width':width,'height':height},device_scale_factor=1)
                failures=[]
                page.on('pageerror',lambda error:failures.append(str(error)))
                page.on('requestfailed',lambda req:failures.append(f'{req.url} {req.failure}'))
                for name,_,_ in previews:
                    response=page.goto(base+'/presentation/qa/'+name+'_preview.html',wait_until='networkidle')
                    assert response.status==200
                    assert page.evaluate('document.characterSet')=='UTF-8'
                    broken=page.locator('img').evaluate_all('(images)=>images.filter(i=>!i.complete||i.naturalWidth===0).map(i=>i.src)')
                    assert not broken,(broken,failures)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'{name} overflows {label}'
                    if name not in ('kit','readme'):
                        page.locator('summary').click()
                        assert page.locator('details').get_attribute('open') is not None
                        page.locator('summary').click()
                    page.screenshot(path=str(qa/f'{name}_{label}.png'),full_page=True)
                    report['browser'].append({'layout':label,'document':name,'images':page.locator('img').count(),'overflow':False})
                relief=next((root/'parts').glob('*/groove_relief.svg'),None)
                if label=='desktop' and relief:
                    page.goto(base+'/'+relief.relative_to(root).as_posix(),wait_until='networkidle')
                    assert page.locator('svg').count()==1
                    page.locator('svg').screenshot(path=str(qa/'corner_relief_section.png'))
                bearing=next((root/'parts').glob('*/rear_bearing.svg'),None)
                if label=='desktop' and bearing:
                    page.goto(base+'/'+bearing.relative_to(root).as_posix(),wait_until='networkidle')
                    assert page.locator('svg').count()==1
                    page.locator('svg').screenshot(path=str(qa/'corner_rear_bearing.png'))
                if label=='desktop':
                    for plan in sorted((root/'parts').glob('*_rail_turn_up_4_width_*/rail_plan.svg')):
                        page.goto(base+'/'+plan.relative_to(root).as_posix(),wait_until='networkidle')
                        assert page.locator('svg').count()==1
                        angle=plan.parent.name.split('_diameter_')[1].split('_degree')[0]
                        page.locator('svg').screenshot(path=str(qa/f'turn_up_{angle}.png'))
                    for length in (10,15):
                        plan=root/'parts'/f'oopp_part_wheel_rail_threaded_rod_rail_length_4_width_{length}_height_filament_reel_64_mm_track_spacing'/'rail_plan.svg'
                        if not plan.is_file(): continue
                        page.goto(base+'/'+plan.relative_to(root).as_posix(),wait_until='networkidle')
                        clipped=page.locator('svg').evaluate('''svg=>{
                            const v=svg.viewBox.baseVal;
                            return Array.from(svg.querySelectorAll('path,rect,circle,polygon')).some(node=>{
                                const b=node.getBBox();
                                return b.x<v.x-.1||b.y<v.y-.1||b.x+b.width>v.x+v.width+.1||b.y+b.height>v.y+v.height+.1;
                            });
                        }''')
                        assert not clipped,f'Length-{length} plan geometry is clipped'
                        page.locator('svg').screenshot(path=str(qa/f'rail_plan_{length}.png'))
                        report['browser'].append({'document':f'length {length} SVG plan','geometry_clipped':False})
                    key=next((root/'parts').glob('*_rail_length_1_width_1_height/end_key.svg'),None)
                    if key:
                        page.goto(base+'/'+key.relative_to(root).as_posix(),wait_until='networkidle')
                        page.locator('svg').screenshot(path=str(qa/'end_key_detail.png'))
                page.goto(base+'/presentation/assembly_instructions.html',wait_until='networkidle')
                assert page.locator('#status').inner_text()=='Page 1 / 12'
                page.screenshot(path=str(qa/f'viewer_cover_{label}.png'))
                page.locator('#jump').select_option('page-03')
                assert page.locator('#status').inner_text()=='Page 3 / 12'
                assert page.locator('#links a').count()==24
                page.screenshot(path=str(qa/f'viewer_parts_{label}.png'))
                page.locator('#next').click()
                assert page.locator('#status').inner_text()=='Page 4 / 12'
                page.locator('#jump').select_option('page-07')
                assert page.locator('#links a').count()==26
                page.locator('#zoom').click()
                assert page.locator('#zoom').get_attribute('aria-pressed')=='true'
                page.screenshot(path=str(qa/f'viewer_steps_zoom_{label}.png'))
                for index in range(1,13):
                    page.locator('#jump').select_option(f'page-{index:02d}')
                    assert page.locator('#page').evaluate('(i)=>i.complete&&i.naturalWidth>0')
                assert not failures,failures
                report['browser'].append({'layout':label,'document':'offline viewer','pages':12,'parts_links':24,'step_links':26,
                    'navigation_and_zoom':'PASS','console_errors':failures})
                page.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    (qa/'delivery_review.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    from presentation.scripts.lib.verify_offline import verify
    from working_track import design
    kit,_=design()
    guide=kit/'assembly/assembly_instructions.pdf'
    verify(guide.with_suffix('.html'),guide,kit/'cutting.pdf',kit/'cut_list.csv')
    print(f'PASS: {len(ddict_files)} sliced 3MFs match production sources; desktop/mobile README and 12-page viewer checks passed.')


if __name__=='__main__': main()
