"""Make coincident STL edges conform without adding or moving surfaces."""
import numpy as np


def conform_collinear_edges(mesh, **kwargs):
    tolerance = kwargs.get('tolerance', 1e-8)
    max_passes = kwargs.get('max_passes', 8)
    splits=0
    for _ in range(max_passes):
        counts=np.bincount(mesh.edges_unique_inverse)
        boundary=np.flatnonzero(counts==1)
        if not len(boundary):
            break
        vertices=np.unique(mesh.edges_unique[boundary])
        changes={}
        for edge_id in boundary:
            a,b=mesh.edges_unique[edge_id]
            start=mesh.vertices[a]
            vector=mesh.vertices[b]-start
            length_squared=float(vector@vector)
            if length_squared<=tolerance*tolerance:
                continue
            offsets=mesh.vertices[vertices]-start
            t=offsets@vector/length_squared
            distance=np.linalg.norm(offsets-t[:,None]*vector,axis=1)
            inside=(distance<=tolerance)&(t>tolerance/length_squared**.5)&(t<1-tolerance/length_squared**.5)
            candidates=vertices[inside]
            if not len(candidates):
                continue
            owner=int(np.flatnonzero((mesh.faces_unique_edges==edge_id).any(axis=1))[0])
            if owner in changes:
                continue
            face=mesh.faces[owner]
            i=int(np.flatnonzero(face==a)[0])
            if face[(i+1)%3]!=b:
                a,b=b,a
                i=int(np.flatnonzero(face==a)[0])
            c=face[(i+2)%3]
            start=mesh.vertices[a]
            vector=mesh.vertices[b]-start
            order=np.argsort((mesh.vertices[candidates]-start)@vector)
            chain=[a,*candidates[order],b]
            changes[owner]=[[u,v,c] for u,v in zip(chain,chain[1:])]
        if not changes:
            break
        keep=np.ones(len(mesh.faces),dtype=bool)
        keep[list(changes)]=False
        replacements=np.asarray([face for faces in changes.values() for face in faces])
        mesh.faces=np.vstack([mesh.faces[keep],replacements])
        splits+=sum(len(faces)-1 for faces in changes.values())
    return splits
