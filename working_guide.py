"""Build the illustrated example-track booklet and its identical offline viewer."""
import working_cut
import working_track
from working_printed_pieces import book_part
from oomp_labels import alpha_codes, digest_for
from presentation.scripts.lib.assembly_offline import publish_offline_guide
import csv
import json
from pathlib import Path
import sys
import shutil

import fitz
from PIL import Image,ImageDraw
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader,simpleSplit

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'presentation/scripts/lib'))
from assembly_book_pages import page_plan
from assembly_book_sheets import draw_parts_page,draw_workshop_page,sheet_fonts


def main(**kwargs):
    page_dpi=kwargs.get('page_dpi',144)
    p=ROOT/'presentation'
    data=json.loads((p/'project.json').read_text(encoding='utf-8'))
    raw=p/'raw'
    pages=p/'pages'
    pages.mkdir(exist_ok=True)
    fonts=sheet_fonts()
    bold,regular,mono,_=fonts
    style={'page_mm':[297,210],'margin_mm':10,'border_width_pt':.6,'component_border_width_pt':.45,
        'gutter_mm':6,'font_body_pt':10,'quantity_pt':11,'font_url_prefix_pt':8,'font_code_pt':9}
    folder,kit=working_track.design()
    working_track.pictures()
    dest=folder/'assembly'
    dest.mkdir(exist_ok=True)
    inventory={'printed':[],'hardware':[]}
    for row,spec in zip(json.loads((folder/'pieces.json').read_bytes()),kit['oobb_details']['printed_pieces'],strict=True):
        item=book_part(row,working_track.PROJECT)
        component=spec['component']
        item.update(ref='P2' if component=='corner' else 'P1',oomp_id=kit['oobb_details']['components'][component])
        if component!=item['key']:
            shutil.copyfile(raw/f"part_{component}.png",raw/f"part_{item['key']}.png")
        inventory['printed'].append(item)
    for item,key in zip(data['hardware'],('rod1000','rod300','nut'),strict=True):
        code=alpha_codes(digest_for(item['id']))[1]
        inventory['hardware'].append(dict(item,key=key,identity_source=item['url'],md5_6_alpha=code,
                                          short_url='https://oom.lt/a/'+code))
    book={'style':style,'configuration_title':'64 mm track   /   R90',
        'book':{'parts_title':'Parts','summary_title':'Printed parts','hardware_title':'Purchased hardware'},
        'summary_inventory':inventory,'cut':working_cut.schedule(folder,kit)}
    plan=page_plan(step_count=len(data['steps']),cut_sheet_count=2)
    book['book_pages']=plan
    working_cut.publish(folder,book)
    totals={item['ref']:item['quantity'] for item in data['printed_parts']+data['hardware']}
    steps=[]
    for step in data['steps']:
        steps.append({key:4 if key=='H3' else totals[key] for key in step['add']})
    if len(steps)!=4 or any(sum(s.get(k,0) for s in steps)!=n for k,n in totals.items()):
        raise ValueError('Assembly parts differ from the bill of materials')
    manifest=dict(configuration_title=book['configuration_title'],page_plan=plan,kit_id=folder.name,
        summary_inventory=inventory,steps=data['steps'],step_inventory=steps,cut_list=book['cut'],
        physical_printed_pieces=len(inventory['printed']),physical_hardware_pieces=sum(i['quantity'] for i in inventory['hardware']),
        scope='The illustrative reel and car are excluded from the track kit.')
    (dest/'assembly_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
    with (dest/'parts.csv').open('w',newline='',encoding='utf8') as stream:
        writer=csv.writer(stream,lineterminator='\n')
        writer.writerow(['ref','kind','name','quantity','oomp_id','source_or_url','notes','index','alpha_url','bip_url','md5_url','oomp_url'])
        for kind,items in inventory.items():
            for item in items:
                links=item.get('links',{})
                writer.writerow([item['ref'],kind,item['name'],item['quantity'],item['oomp_id'],item['identity_source'],
                                 item.get('use',''),item.get('index',''),item['short_url'],links.get('bip',''),
                                 links.get('md5',''),links.get('oomp','')])
    width,height=297*mm,210*mm
    pdf_path=dest/'assembly_instructions.pdf'
    pdf=Canvas(str(pdf_path),pagesize=(width,height),invariant=1)
    pdf.setTitle('OOBB wheel rail - 64 mm example track')
    pdf.setAuthor('OOBB')

    def paragraph(text,x,y,w,size=11):
        pdf.setFont(regular,size)
        for line in simpleSplit(text,regular,size,w):
            pdf.drawString(x,y,line)
            y-=size*1.35
        return y

    def image(name,x,y,w,h):
        with Image.open(raw/(name+'.png')) as source:
            sw,sh=source.size
            factor=min(w/sw,h/sh)
            pdf.drawImage(ImageReader(source),x+(w-sw*factor)/2,y+(h-sh*factor)/2,
                sw*factor,sh*factor,mask='auto')

    def header(title):
        pdf.setFillColorRGB(.08,.12,.13)
        pdf.setFont(bold,25)
        pdf.drawString(36,height-47,title)

    for number,page in enumerate(plan,1):
        kind=page['kind']
        if kind=='cover':
            header('OOBB wheel rail')
            pdf.linkURL(working_track.PROJECT,(35,height-53,225,height-20),thickness=0)
            paragraph('Build the 64 mm straight-and-bend example',36,height-73,width-72,15)
            image('hero_reel',35,72,width-70,height-168)
            paragraph('Eight straight sections, one R90 corner. M6 threaded-rod joins.',36,55,width-72,11)
        elif kind=='details':
            header('The example track')
            image('printed_details',30,80,485,430)
            y=height-100
            for text in ('64 mm between groove centres.','Five 74 mm body-length straights form the approach; three form the exit.',
                'R90 inner groove radius and 154 mm outer groove radius.','6 mm deep grooves and matching underside keys.',
                'Corner nut pockets start 15 mm behind each join face.',
                f"Cut A1 and A2 to {book['cut'][0]['finished_length_mm']} mm and B1 and B2 to {book['cut'][2]['finished_length_mm']} mm. Deburr the ends.",
                'Print straights female/joined end down. Print the corner track-face-down.',
                'The unchanged OOMP Bambu Lab RSP001 model is 200 mm diameter and 67 mm wide. Cornering and loads need a physical trial.'):
                y=paragraph(text,535,y,268,11)-13
            paragraph('Select a part name to open its source. The adjacent code opens its oom.lt short link.',36,52,width-72,10)
        elif kind=='parts':
            draw_parts_page(pdf,data=book,raw=raw)
        elif kind in ('cut_list','cut_sheet'):
            working_cut.draw(pdf,book,page)
        elif kind=='instructions':
            header('Build the track')
            cell_w=(width-90)/2
            cell_h=(height-115)/2
            for index,step in enumerate(data['steps']):
                col,row=index%2,index//2
                x=35+col*(cell_w+20)
                top=height-80-row*(cell_h+9)
                pdf.setStrokeColorRGB(.4,.45,.45)
                pdf.setLineWidth(.4)
                pdf.rect(x,top-cell_h,cell_w,cell_h)
                pdf.setFont(bold,18)
                pdf.drawString(x+12,top-24,str(index+1))
                additions=steps[index]
                entries=[item for group in inventory.values() for item in group if item['ref'] in additions]
                inset=112 if entries else 0
                image(step['image'],x+10,top-cell_h+52,cell_w-20-inset,cell_h-80)
                if entries:
                    left=x+cell_w-inset
                    pdf.setFont(bold,9)
                    pdf.drawString(left,top-16,'Parts for this step')
                    for i,item in enumerate(entries):
                        y=top-31-i*13
                        name=item['key'].replace('_',' ').title()
                        qty=min(item['quantity'],additions[item['ref']])
                        label={'rod1000':'A1 + A2','rod300':'B1 + B2','nut':f'{qty} × M6'}.get(item['key'],name)
                        pdf.setFont(regular,7.5)
                        pdf.drawString(left,y,label)
                        pdf.linkURL(item['identity_source'],(left,y-2,left+48,y+8),thickness=0)
                        pdf.setFont(mono,8)
                        pdf.drawRightString(x+cell_w-10,y,item['md5_6_alpha'])
                        pdf.linkURL(item['short_url'],(x+cell_w-58,y-2,x+cell_w-10,y+8),thickness=0)
                    if entries[0]['key']=='nut':
                        image('part_nut',left+7,top-102,70,55)
                paragraph(step['action'],x+12,top-cell_h+33,cell_w-24,9.5)
        elif kind=='summary':
            header('5')
            image('step_4_finished',35,35,width-70,height-93)
        elif kind=='spacer':
            draw_workshop_page(pdf,data=book,page=page)
        else:
            header('Make it your own')
            paragraph('Rebuild the parts, printer projects and illustrations',40,height-115,width-80,16)
            pdf.setFont(mono,17)
            pdf.drawString(40,height-155,'python action_make_all.py --slice')
            paragraph('Edit config/part_details/<id>/working.yaml and the working_* routines.',40,height-200,width-80,12)
            paragraph('Track design and build instructions',40,260,width-80,14)
            paragraph(working_track.PROJECT,40,235,width-80)
            pdf.linkURL(working_track.PROJECT,(40,231,width-40,250),thickness=0)
            paragraph('Hardware catalogue',40,190,width-80,14)
            url='https://github.com/oomlout/oomp_hardware_bolt_version_5'
            pdf.setFont(regular,11)
            pdf.drawString(40,165,url)
            pdf.linkURL(url,(40,161,width-40,180),thickness=0)
            paragraph('OOBB base and presentation guidance',40,125,width-80,14)
            url='https://github.com/oomlout/oomlout_oobb_version_5'
            pdf.setFont(regular,11)
            pdf.drawString(40,100,url)
            pdf.linkURL(url,(40,96,width-40,115),thickness=0)
        pdf.setFillColorRGB(.35,.39,.39)
        pdf.setFont(regular,8)
        pdf.drawString(35,7,'AI-generated CAD images and instructions. Errors possible.')
        pdf.drawRightString(width-35,7,str(number))
        pdf.showPage()
    pdf.save()
    slides=[]
    sheet=Image.new('RGB',(440*3,325*4),'#d8dcda')
    document=fitz.open(pdf_path)
    for index,(page,record) in enumerate(zip(document,plan,strict=True),1):
        image_path=pages/f'page-{index}.png'
        page.get_pixmap(dpi=page_dpi,alpha=False).save(image_path)
        label=record.get('title',record['kind'].replace('_',' ').title())
        if record['kind']=='cut_sheet':
            label+=' '+str(record['number'])
        slides.append(dict(id=f'page-{index:02d}',number=index,label=label,kind=record['kind'],
                           steps=[1,2,3,4] if record['kind']=='instructions' else []))
        with Image.open(image_path) as im:
            im.thumbnail((420,297))
            tile=Image.new('RGB',(440,325),'white')
            tile.paste(im,((440-im.width)//2,5))
            ImageDraw.Draw(tile).text((12,305),f'{index}. {label}',fill='black')
            sheet.paste(tile,(((index-1)%3)*440,((index-1)//3)*325))
    sheet.save(p/'contact_sheet.png')
    publish_offline_guide(pdf=pdf_path,title='OOBB rail / 64 mm track',slides=slides,step_count=len(steps),
                          project_url=working_track.PROJECT,dpi=page_dpi,attachments={
                              'Save cut sheet':folder/'cutting.pdf','Save cut list':folder/'cut_list.csv'})
    shutil.copyfile(pdf_path,p/'assembly-guide.pdf')
    for name in ('assembly_instructions.html','parts.csv','assembly_manifest.json'):
        shutil.copyfile(dest/name,p/name)
    # Independent extraction catches missing text and clipped text runs.
    errors=[]
    for index,page in enumerate(document,1):
        if 'AI-generated' not in page.get_text(): errors.append(f'Missing AI footer {index}')
        for x0,y0,x1,y1,*rest in page.get_text('words'):
            if min(x0,y0)<0 or x1>width+.2 or y1>height+.2: errors.append(f'Clipped text page {index}')
    document.close()
    report={'status':'PASS' if not errors else 'FAIL','pages':len(plan),'printed_pieces':data['geometry']['printed_count'],'hardware_pieces':12,
        'steps':4,'page_order':[r['kind'] for r in plan],'errors':errors,'scope':'Digital document checks; physical build untested.'}
    (p/'qa/guide_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if errors: raise ValueError(errors)


if __name__=='__main__': main()
