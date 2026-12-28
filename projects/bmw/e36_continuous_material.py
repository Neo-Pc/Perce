"""Smooth original-coordinate masks for the untextured STL E36.
Uses stable per-vertex rest coordinates so the finish stays attached as the body deforms.
"""
import bpy
from mathutils import Vector
scale=4.68/4.441812

def apply(objects):
    m=bpy.data.materials.new('E36 continuous PBR finish');m.use_nodes=True;nt=m.node_tree;nd=nt.nodes;lk=nt.links;nd.clear()
    attr=nd.new('ShaderNodeAttribute');attr.attribute_name='e36_rest_xyz'
    sep=nd.new('ShaderNodeSeparateXYZ');lk.new(attr.outputs['Vector'],sep.inputs[0]);x,y,z=sep.outputs[:3]
    def math(op,a,b=None):
        n=nd.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate([a,b]):
            if v is None:continue
            if isinstance(v,(float,int)):n.inputs[i].default_value=v
            else:lk.new(v,n.inputs[i])
        return n.outputs[0]
    def smooth(a,l,h):
        n=nd.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';n.clamp=True
        lk.new(a,n.inputs['Value']);n.inputs['From Min'].default_value=l;n.inputs['From Max'].default_value=h
        return n.outputs[0]
    def between(v,a,b,e=.010):return math('MINIMUM',smooth(v,a-e,a+e),math('SUBTRACT',1,smooth(v,b-e,b+e)))
    def union(*a):
        v=a[0]
        for q in a[1:]:v=math('MAXIMUM',v,q)
        return v
    def intersect(*a):
        v=a[0]
        for q in a[1:]:v=math('MINIMUM',v,q)
        return v
    def poly(a,b,pts,edge=.015):
        signed=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))
        sign=1 if signed>0 else -1
        vals=[]
        for i,(u,v) in enumerate(pts):
            q,r=pts[(i+1)%len(pts)];du=q-u;dv=r-v;norm=(du*du+dv*dv)**.5
            first=math('MULTIPLY',math('SUBTRACT',b,v),sign*du/norm);second=math('MULTIPLY',math('SUBTRACT',a,u),-sign*dv/norm);dist=math('ADD',first,second)
            vals.append(smooth(dist,-edge,edge))
        return intersect(*vals)
    ay=math('ABSOLUTE',y)
    side=intersect(smooth(ay,.40,.48),union(poly(x,z,[(-.56,.74),(.22,.74),(.22,1.08),(-.28,1.05)]),poly(x,z,[(.29,.74),(1.06,.76),(1.02,.92),(.82,1.075),(.29,1.08)])))
    front=intersect(between(x,-.80,-.26,.018),between(z,.72,1.085,.017),math('SUBTRACT',1,smooth(ay,.45,.61)))
    rear=intersect(between(x,.98,1.50,.017),between(z,.83,1.09,.017),math('SUBTRACT',1,smooth(ay,.45,.60)))
    glazing=union(side,front,rear)
    f=math('SUBTRACT',1,smooth(x,-2.015,-1.92));r=smooth(x,1.92,2.025)
    grille=intersect(f,between(z,.32,.465),between(ay,.055,.285))
    intake=intersect(f,between(z,.01,.18,.012),math('SUBTRACT',1,smooth(ay,.48,.60)))
    trim=union(grille,intake,intersect(union(f,r),between(z,.19,.243,.007)),intersect(smooth(ay,.70,.76),between(z,.21,.275,.008)),math('SUBTRACT',1,smooth(z,-.02,.035)))
    lamp=intersect(f,between(z,.335,.47,.008),between(ay,.30,.68,.009))
    turn=intersect(f,between(z,.34,.47,.009),between(ay,.68,.79,.008))
    tail=intersect(r,between(z,.50,.72,.01),between(ay,.42,.79,.01))
    # Custom continuous shader with physically sensible roughness and modest specular levels.
    def pbr(name,rgb,metal,rough,spec=.35,coat=0):
        p=nd.new('ShaderNodeBsdfPrincipled');p.label=name;p.inputs['Base Color'].default_value=(*rgb,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Specular IOR Level'].default_value=spec;p.inputs['Coat Weight'].default_value=coat;p.inputs['Coat Roughness'].default_value=.28;return p.outputs['BSDF']
    def mix(base,b,mask):
        n=nd.new('ShaderNodeMixShader');lk.new(mask,n.inputs[0]);lk.new(base,n.inputs[1]);lk.new(b,n.inputs[2]);return n.outputs[0]
    s=pbr('Deep blue metallic paint',(.025,.062,.17),.64,.29,.30,.16)
    s=mix(s,pbr('Black rubber and grille',(.012,.016,.021),.02,.58),trim)
    s=mix(s,pbr('Tinted glazing',(.014,.022,.035),.05,.34,.20,.02),glazing)
    s=mix(s,pbr('Headlamp reflectors',(.32,.36,.42),.63,.32,.30,.04),lamp)
    s=mix(s,pbr('Amber marker',(.72,.36,.055),.20,.33,.32,.07),turn)
    s=mix(s,pbr('Red taillamp',(.50,.018,.024),.12,.28,.32,.08),tail)
    out=nd.new('ShaderNodeOutputMaterial');lk.new(s,out.inputs['Surface'])
    for o in objects:
        if 'wheel' in o.name:continue
        attr=o.data.attributes.new('e36_rest_xyz','FLOAT_VECTOR','POINT')
        for v in o.data.vertices:
            w=o.matrix_world@v.co;attr.data[v.index].vector=(w.y/scale,-w.x/scale,(w.z-.01)/scale-.20010284)
        o.data.materials.clear();o.data.materials.append(m);o.data.materials.append(bpy.data.materials['plastic_Studio'])
        for p in o.data.polygons:p.material_index=0
        for mod in o.modifiers:
            if mod.type=='SOLIDIFY':mod.material_offset=1;mod.material_offset_rim=1
    return m

if __name__=='__main__':
    sc=bpy.context.scene
    # Open the mechanical V2 at original pose before assigning stable rest coordinates.
    sc.frame_set(1)
    objs=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('E36_panel_')]
    apply(objs)
    sc.cycles.samples=18
    sc.render.filepath='./e36_material_v3_test.png'
    bpy.ops.wm.save_as_mainfile(filepath='./mechanical_material_v3_test.blend')
    bpy.ops.render.render(write_still=True)
