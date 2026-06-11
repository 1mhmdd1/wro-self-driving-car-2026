// Servo mount + horn clearance — bolts to deck front
include <chassis_params.scad>

$fn = 24;

module servo_mount() {
  difference() {
    union() {
      cube([servo_l + 12, servo_w + 12, 4]);
      translate([6, 6, 4])
        cube([servo_l, servo_w, servo_h]);
    }
    translate([6 + 2, 6 + 2, 4])
      cube([servo_l - 4, servo_w - 4, servo_h + 2]);
    // Servo horn rotation pocket
    translate([6 + servo_l / 2, 6 + servo_w / 2, 4])
      cylinder(h = servo_h + 2, d = 22);
    // Deck mount M3
    for (dx = [8, servo_l + 4])
      translate([dx, (servo_w + 12) / 2, -0.1])
        cylinder(h = 6, d = 3.2);
  }
}

servo_mount();
