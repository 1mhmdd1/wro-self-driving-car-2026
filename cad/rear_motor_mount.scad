// TT-style motor bracket — print ×2 (L and R mirror in slicer)
include <chassis_params.scad>

$fn = 24;

module motor_mount() {
  difference() {
    union() {
      cube([motor_body_l + 8, motor_body_w + 10, 28]);
      translate([4, 5, 28])
        cube([motor_body_l, motor_body_w, 8]);
    }
    // Motor body cavity
    translate([6, 6, 10])
      cube([motor_body_l - 2, motor_body_w - 2, 30]);
    // Shaft exit
    translate([motor_body_l + 4, (motor_body_w + 10) / 2, 12])
      rotate([0, 90, 0])
        cylinder(h = 12, d = motor_shaft_dia + 1);
    // Mount holes
    for (x = [10, 10 + motor_hole_spacing])
      translate([x, (motor_body_w + 10) / 2, -0.1])
        cylinder(h = 35, d = 3.2);
    // Axle clamp channel (top)
    translate([motor_body_l + 2, (motor_body_w + 10) / 2, 20])
      rotate([0, 90, 0])
        cylinder(h = 14, d = axle_dia + eps);
  }
}

motor_mount();
