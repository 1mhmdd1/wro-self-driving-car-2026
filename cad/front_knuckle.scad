// Front steering knuckle — print 2 (left/right mirror)
include <chassis_params.scad>

$fn = 24;

knuckle_h = 32;
kingpin_d = 3.2;
wheel_axle_d = 3;

module front_knuckle() {
  difference() {
    union() {
      cube([22, 28, knuckle_h]);
      translate([11, 14, knuckle_h - 8])
        rotate([0, 90, 0])
          cylinder(h = 14, d = wheel_width - 4, center = true);
    }
    // Kingpin (vertical)
    translate([6, 14, -0.1])
      cylinder(h = knuckle_h + 2, d = kingpin_d);
    // Wheel axle
    translate([11, 14, knuckle_h - 8])
      rotate([0, 90, 0])
        cylinder(h = 20, d = wheel_axle_d, center = true);
    // Tie rod hole
    translate([18, 22, 16])
      rotate([90, 0, 0])
        cylinder(h = 10, d = 2.2, center = true);
  }
}

front_knuckle();
