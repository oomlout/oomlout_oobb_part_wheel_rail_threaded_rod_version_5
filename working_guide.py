"""Build the illustrated example-track booklet and its identical offline viewer."""
import base64
import csv
import json
from pathlib import Path
import sys
import shutil
import subprocess

import fitz
from PIL import Image,ImageOps,ImageDraw
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader,simpleSplit

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'presentation/scripts/lib'))
from assembly_book_pages import page_plan
from assembly_book_sheets import draw_parts_page,draw_workshop_page,sheet_fonts


def main(**kwargs):
    page_dpi=kwargs.get('page_dpi',120)
    p=ROOT/'presentation'
    data=json.loads((p/'project.json').read_text(encoding='utf-8'))
    raw=p/'raw'
    pages=p/'pages'
    pages.mkdir(exist_ok=True)
    fonts=sheet_fonts()
    bold,regular,mono,_=fonts
    style={'page_mm':[297,210],'margin_mm':10,'border_width_pt':.6,'component_border_width_pt':.45,
        'gutter_mm':6,'font_body_pt':10,'quantity_pt':11,'font_url_prefix_pt':8,'font_code_pt':9}
    inventory={'printed':data['printed_parts'],'hardware':[]}
    for item,key in zip(data['hardware'],('rod1000','rod300','nut')):
        inventory['hardware'].append({**item,'key':key})
    book={'style':style,'configuration_title':'64 mm example track',
        'book':{'parts_title':'Parts','summary_title':'Printed parts','hardware_title':'Purchased hardware'},
        'summary_inventory':inventory}
    plan=page_plan(step_count=len(data['steps']))
    manifest={'configuration_title':book['configuration_title'],'page_plan':plan,
        'summary_inventory':inventory,'steps':data['steps'],'physical_printed_pieces':data['geometry']['printed_count'],
        'physical_hardware_pieces':12,'revision':'2026-12-09',
        'scope':'Example track only. The illustrative reel and car are excluded from the printable BOM.'}
    ddict_step_inventory=[]
    ddict_step_inventory.append({'P1':data['printed_parts'][0]['quantity'],'P2':1,'H1':2,'H2':2})
    ddict_step_inventory.append({'H3':4})
    ddict_step_inventory.append({})
    ddict_step_inventory.append({'H3':4})
    manifest['step_inventory']=ddict_step_inventory
    (p/'assembly_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    with (p/'parts.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=['ref','kind','name','quantity','oomp_id','source_or_url','notes'])
        writer.writeheader()
        for kind,items in inventory.items():
            for item in items:
                writer.writerow({'ref':item['ref'],'kind':kind,'name':item['name'],'quantity':item['quantity'],
                    'oomp_id':item['oomp_id'],'source_or_url':item.get('stl',item.get('url','')),'notes':item.get('use','')})
    width,height=297*mm,210*mm
    pdf=Canvas(str(p/'assembly-guide.pdf'),pagesize=(width,height))
    pdf.setTitle('OOBB wheel rail - 64 mm example track')
    pdf.setAuthor('Martin McDoozle / AI-assisted documentation')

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
            paragraph('Build the 64 mm straight-and-bend example',36,height-73,width-72,15)
            image('hero_reel',35,72,width-70,height-168)
            paragraph('Eight straight sections, one R90 corner. M6 threaded-rod joins.',36,55,width-72,11)
        elif kind=='details':
            header('The example track')
            image('printed_details',30,80,485,430)
            y=height-100
            for text in ('64 mm between groove centres.','Five 74 mm body-length straights form the approach; three form the exit.',
                'R90 inner groove radius; 154 mm outer groove radius.','6 mm deep grooves and matching underside keys.',
                'Corner nut pockets start 15 mm behind each join face.','Cut two M6 rods to 400 mm and two to 250 mm; deburr the ends.',
                'Print straights female/joined end down. Print the corner track-face-down.',
                'The unchanged OOMP Bambu Lab RSP001 model is 200 mm diameter and 67 mm wide. Cornering and loads need a physical trial.'):
                y=paragraph(text,535,y,268,11)-13
            paragraph('Design brief: Martin McDoozle. OOBB and OOMP sources: oomlout. Revision 2026-12-09.',36,52,width-72,9)
        elif kind=='parts':
            draw_parts_page(pdf,data=book,raw=raw)
            for index,item in enumerate(data['hardware']):
                x=40+index*250
                label=item['ref']+' - '+item['id'].replace('hardware_','').replace('_',' ')
                pdf.setFont(regular,8)
                pdf.drawString(x,18,label)
                pdf.linkURL(item['url'],(x,16,x+235,27),relative=0,thickness=0)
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
                image(step['image'],x+26,top-cell_h+48,cell_w-38,cell_h-78)
                paragraph(step['action'],x+12,top-cell_h+34,cell_w-24,9.5)
        elif kind=='summary':
            header('5. Finished track')
            image('step_4_finished',35,95,width-70,height-178)
            paragraph('Check the underside keys are seated and the nuts are accessible. Roll the chosen reel by hand on the straight first.',36,77,width-72,12)
            paragraph('R90 cornering remains a prototype. Reel: OOMP Bambu Lab RSP001 catalogue mesh; car: illustrative assembly.',36,48,width-72,10)
        elif kind=='spacer':
            draw_workshop_page(pdf,data=book,page=page)
        else:
            header('Make it your own')
            paragraph('Rebuild every printable part, printer project and illustration:',40,height-115,width-80,16)
            pdf.setFont(mono,17)
            pdf.drawString(40,height-155,'python action_make_all.py')
            paragraph('Edit populate declarations and the working_* routines. Keep generated geometry as outputs.',40,height-200,width-80,12)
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
    executable=shutil.which('pdftoppm')
    if executable:
        subprocess.run([executable,'-r',str(page_dpi),'-png',str(p/'assembly-guide.pdf'),str(pages/'page')],check=True)
    else:
        document=fitz.open(p/'assembly-guide.pdf')
        for index,page in enumerate(document,1):
            page.get_pixmap(matrix=fitz.Matrix(page_dpi/72,page_dpi/72),alpha=False).save(pages/f'page-{index}.png')
    document=fitz.open(p/'assembly-guide.pdf')
    slides=[]
    images={}
    thumb_rows=[]
    for index,(page,record) in enumerate(zip(document,plan),1):
        image_path=pages/f'page-{index}.png'
        images[str(index)]='data:image/png;base64,'+base64.b64encode(image_path.read_bytes()).decode()
        links=[]
        for link in page.get_links():
            if link.get('uri'):
                rect=link['from']
                links.append({'url':link['uri'],'rect':[rect.x0/width,rect.y0/height,rect.width/width,rect.height/height]})
        slides.append({'id':f'page-{index}','image':str(index),'number':index,'label':record.get('title',record['kind'].title()),
            'kind':record['kind'],'steps':[1,2,3,4] if record['kind']=='instructions' else [],'links':links})
        with Image.open(image_path) as im:
            im.thumbnail((420,297))
            tile=Image.new('RGB',(440,325),'white')
            tile.paste(im,((440-im.width)//2,5))
            ImageDraw.Draw(tile).text((12,305),f'{index}. {slides[-1]["label"]}',fill='black')
            thumb_rows.append(tile)
    sheet=Image.new('RGB',(440*2,325*4),'#d8dcda')
    for i,tile in enumerate(thumb_rows): sheet.paste(tile,((i%2)*440,(i//2)*325))
    sheet.save(p/'contact_sheet.png')
    template=ROOT/'presentation/templates/assembly_page_viewer.html'
    html=template.read_text(encoding='utf-8').replace('__TITLE__','OOBB rail - example track guide')
    html=html.replace('__PROJECT_URL__','https://github.com/oomlout/oomlout_oobb_version_5').replace('>GitHub</a>','>OOBB base</a>')
    html=html.replace('__DATA__',json.dumps({'slides':slides,'images':images,'step_count':4}))
    (p/'assembly_instructions.html').write_text(html,encoding='utf-8')
    # Independent extraction catches missing text and clipped text runs.
    errors=[]
    for index,page in enumerate(document,1):
        if 'AI-generated' not in page.get_text(): errors.append(f'Missing AI footer {index}')
        for x0,y0,x1,y1,*rest in page.get_text('words'):
            if min(x0,y0)<0 or x1>width+.2 or y1>height+.2: errors.append(f'Clipped text page {index}')
    report={'status':'PASS' if not errors else 'FAIL','pages':len(plan),'printed_pieces':data['geometry']['printed_count'],'hardware_pieces':12,
        'steps':4,'page_order':[r['kind'] for r in plan],'errors':errors,'scope':'Digital document checks; physical build untested.'}
    (p/'qa/guide_validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    if errors: raise ValueError(errors)


if __name__=='__main__': main()
