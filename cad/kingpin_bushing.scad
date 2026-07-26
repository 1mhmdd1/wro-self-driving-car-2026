// Kingpin bushings/spacers — print several
// Use with M3 bolts as front steering kingpins.
include <chassis_params.scad>

$fn = 32;

bushing_h = 8;
outer_d = 7;
inner_d = 3.2; // M3 clearance

module kingpin_bushing() {
  difference() {
    cylinder(h = bushing_h, d = outer_d);
    translate([0, 0, -0.1])
      cylinder(h = bushing_h + 0.2, d = inner_d);
  }
}

// Print 4 at once.
for (x = [0, 12, 24, 36])
  translate([x, 0, 0])
    kingpin_bushing();
