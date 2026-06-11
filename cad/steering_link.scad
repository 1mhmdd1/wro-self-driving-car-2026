// Servo horn extension + tie-rod ball link points
include <chassis_params.scad>

$fn = 20;

link_length = 68;
link_w = 8;
link_t = 4;

module steering_link() {
  difference() {
    union() {
      cube([link_length, link_w, link_t]);
      translate([link_length - 6, link_w / 2, link_t / 2])
        rotate([0, 90, 0])
          cylinder(h = 6, d = 6, center = true);
    }
    // Servo horn screw
    translate([8, link_w / 2, -0.1])
      cylinder(h = link_t + 2, d = servo_horn_hole);
    // Tie rod to knuckles (2 mm wire)
    translate([link_length - 4, link_w / 2, -0.1])
      cylinder(h = link_t + 2, d = 2.2);
    translate([link_length - 18, link_w / 2, -0.1])
      cylinder(h = link_t + 2, d = 2.2);
  }
}

steering_link();
