// OOMP reference model in millimetres. Axial origin is at the first flange.
// The envelope is documented. Internal geometry is illustrative.
$fn = 144;
outer_d = 200;
width = 67;
bore_d = 55;
barrel_d = 86;
flange = 3;
filled = false;
piece = "assembly"; // assembly, spool or winding
hole_d = 2.8;
pitch = 6;
wind_r = 84;
turns = 0;
edge = 0.40;

module flange_disc() {
    difference() {
        rotate_extrude() polygon([[bore_d/2,0],[outer_d/2-edge,0],
            [outer_d/2,edge],[outer_d/2,flange-edge],
            [outer_d/2-edge,flange],[bore_d/2,flange]]);
        linear_extrude(height=flange*3,center=true)
            for (x=[-outer_d/2:pitch:outer_d/2], y=[-outer_d/2:pitch:outer_d/2])
                if (norm([x,y]) > barrel_d/2+2 && norm([x,y]) < outer_d/2-5)
                    translate([x,y]) circle(d=hole_d,$fn=16);
        
    }
}
module spool() {
    union() {
        flange_disc();
        translate([0,0,width-flange]) flange_disc();
        difference() {
            translate([0,0,flange-0.1]) cylinder(d=barrel_d,h=width-2*flange+0.2);
            translate([0,0,-1]) cylinder(d=bore_d,h=width+2);
        }
    }
}
// A continuous annular winding with a ribbed outer layer; no mass or length inference.
module winding() {
    step = (width-2*flange-0.6)/turns;
    z = flange+0.3;
    rotate_extrude() polygon(concat([[barrel_d/2+0.2,z]],
        [for (i=[0:turns-1]) each [[wind_r-0.38,z+i*step],
            [wind_r,z+(i+0.42)*step],[wind_r,z+(i+0.58)*step]]],
        [[wind_r-0.38,z+turns*step],[barrel_d/2+0.2,z+turns*step]]));
}
if (piece != "winding") color("#E3E1DB") spool();
if (filled && piece != "spool") color("#E3E1DB") winding();