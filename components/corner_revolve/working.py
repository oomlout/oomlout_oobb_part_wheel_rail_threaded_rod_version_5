"""A native/SCAD 90 degree revolve, avoiding cuts through complete rings."""
import copy
import sys

ddict_variables=[]
ddict_variables.append({"name":"points","type":"list","default":"required","description":"Closed radius/Z section; omit duplicate closing vertex."})

COMPONENT = {
    "name":"corner_revolve", "name_long":"Quarter revolution of a rail section",
    "description":"Revolve one closed radius/Z section through exactly 90 degrees.",
    "category":"Project geometry", "kind":"primitive", "shape_aliases":[],
    "native_kinds":["corner_revolve"], "entry_point":"action",
    "returns":"An editable quarter-revolved solid.",
    "variables":ddict_variables,
}


def describe():
    return copy.deepcopy(COMPONENT)


define = describe


def action(leaf, *, warnings=None):
    from oobb_solidcraft._loader import load
    from oobb_solidcraft.geometry import operation, transform
    load("polygon").action({"shape":"polygon","points":leaf["points"],"h":1})
    if any(point[0] <= 0 for point in leaf["points"]):
        raise ValueError("Quarter-revolve profile must stay outside the axis")
    geometry = {"kind":"corner_revolve","points":copy.deepcopy(leaf["points"]),
                "source_id":leaf.get("source_id","unknown"),"intent":leaf.get("intent",{})}
    return transform(operation("solid",value=geometry),leaf)


def lower(geometry, *, context, feature, stem, body, sketch):
    source = geometry["source_id"]
    unit = context.parameter(stem+"_profile_unit",1,source)
    points = []
    for radius,z in geometry["points"]:
        points.append([f"{radius!r} * {unit}",f"{-z!r} * {unit}"])
    feature["parameters"]["profile_unit"] = unit
    context.emit("sketch.create",{"plane":"XZ","name":sketch},source)
    context.emit("sketch.line",{"points":points,"closed":True,"infer":False},source)
    context.emit("sketch.solve",{},source)
    context.emit("sketch.finish",{},source)
    context.emit("solid.revolve",{"sketch":sketch,"axis":"Z","angle":"90 deg","operation":"new","name":stem+"_revolve","body_name":body},source)
    return [body]


def scad_action(**kwargs):
    import opsc
    return [opsc.opsc_easy(**kwargs)]


def render(params):
    from solid2 import polygon, rotate_extrude
    return rotate_extrude(angle=90)(polygon(points=params["points"]))


def register_native():
    from oobb_solidcraft.registry import discover
    registry = discover()
    if "corner_revolve" in registry.shapes:
        return
    # Register this project's primitive in this worker only. Shared files stay untouched.
    registry.components["corner_revolve"] = describe()
    registry.shapes["corner_revolve"] = "corner_revolve"
    registry.native_kinds["corner_revolve"] = "corner_revolve"
    original = registry.module
    module = sys.modules[__name__]
    registry.module = lambda name: module if name == "corner_revolve" else original(name)


def register(api):
    if hasattr(api,"_get_shape_lookup"):
        import opsc
        api._get_shape_lookup()["corner_revolve"] = scad_action
        opsc._get_component_render_lookup()["corner_revolve"] = render
    else:
        register_native()
