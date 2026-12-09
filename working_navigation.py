"""Publish full-depth taxonomy navigation with canonical, hash-checked STL copies."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def taxonomy(part):
    keys=sorted((k for k in part if re.fullmatch(r'taxonomy_\d+',k)),key=lambda k:int(k.split('_')[1]))
    return [str(part[k]) for k in keys if part[k] not in ('',None)]


def leaf_path(part):
    # Preserve every declared field, including both corner mounting variants.
    return Path('navigation_oobb').joinpath(*taxonomy(part))


def relative(path,folder):
    return Path(os.path.relpath(path,folder)).as_posix()


def natural(value):
    return [int(x) if x.isdigit() else x for x in re.split(r'(\d+)',str(value))]


def main(**kwargs):
    root=Path(kwargs.get('root',ROOT)).resolve()
    records=kwargs['records']
    render_leaf=kwargs['render_leaf']
    target=(root/'navigation_oobb').resolve()
    if target.parent!=root or target.name!='navigation_oobb':
        raise ValueError('Navigation target is outside the project')
    previous=root/'presentation/navigation_files.json'
    files={str(p.relative_to(target).as_posix()):digest(p) for p in target.rglob('*') if p.is_file()}
    owned=json.loads(previous.read_text()) if previous.is_file() else None
    if target.exists():
        if owned!=files:
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            saved=root/'.archives'/('navigation_before_docs_'+stamp)
            saved.mkdir(parents=True)
            (saved/'files.json').write_text(json.dumps(files,indent=2))
            shutil.move(str(target),str(saved/'navigation_oobb'))
            if any(digest(saved/'navigation_oobb'/name)!=sha for name,sha in files.items()):
                raise ValueError('Navigation archive failed verification')
        else:
            shutil.rmtree(target)
    nodes={target}
    leaves={}
    for record in records:
        folder=root/record['navigation']
        if folder in leaves: raise ValueError('Colliding taxonomy leaves')
        leaves[folder]=record
        folder.mkdir(parents=True,exist_ok=True)
        for parent in (folder,*folder.parents):
            if parent==root: break
            nodes.add(parent)
        (folder/'oomp_id.txt').write_text(record['id']+'\n',encoding='utf-8')
        shutil.copyfile(root/'parts'/record['id']/'3dpr.stl',folder/'3dpr.stl')
        (folder/'README.md').write_text(render_leaf(record,folder),encoding='utf-8')
        if digest(folder/'3dpr.stl')!=record['stl_sha256']: raise ValueError('Navigation mesh mismatch')
    for folder in sorted(nodes,key=str):
        children=sorted((x for x in folder.iterdir() if x.is_dir()),key=lambda x:natural(x.name))
        if folder in leaves:
            # A canonical 60 mm straight leaf can also parent its 64 mm variant.
            if children:
                with (folder/'README.md').open('a',encoding='utf-8') as stream:
                    stream.write('\n### Related variants\n\n')
                    for child in children:
                        stream.write(f'- [{child.name.replace("_"," ")}]({child.name}/)\n')
            continue
        title=folder.name.replace('_',' ') if folder!=target else 'Browse rail parts'
        lines=[f'# {title}','',f'[Project]({relative(root/"README.md",folder)})','']
        for child in children:
            record=leaves.get(child)
            destination=root/'parts'/record['id'] if record else child
            label=record['label'] if record else child.name.replace('_',' ')
            lines.append(f'- [{label}]({relative(destination,folder)}/)')
        (folder/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    published={str(p.relative_to(target).as_posix()):digest(p) for p in target.rglob('*') if p.is_file()}
    previous.write_text(json.dumps(published,indent=2)+'\n',encoding='utf-8')
    return {'leaves':len(leaves),'files':len(published),'hashes_match':True}
