// Pi + Arduino stack — vented cover + Arduino base (poster layout)
// Export: pi_stack_cover.stl (default) and pi_stack_base.stl (toggle PART below)
//
// Hardware:
//   4× M2.5×10 mm female-female standoffs
//   8× M2.5×6 mm screws (4 base→standoffs, 4 cover→standoffs)
//   Arduino Nano on base (tape or 2× M2 screws in optional holes)
include <chassis_params.scad>

$fn = 32;

PART = "cover"; // "cover" | "base"

plate_l = pi_board_l + 8;
plate_w = pi_board_w + 8;
cover_t = 3;
base_t = 3;
boss_h = 6;
boss_d = 6;
m25 = 2.8;
m3 = 3.2;

module pi_mount_holes(h, d) {
  for (dx = [-1, 1], dy = [-1, 1])
    translate([plate_l / 2 + dx * pi_hole_x / 2, plate_w / 2 + dy * pi_hole_y / 2, -0.1])
      cylinder(h = h, d = d);
}

module vent_slots(t) {
  span = pi_board_w + 4;
  n = floor((pi_board_l - 8) / 8);
  for (i = [0:n - 1])
    translate([4 + i * 8, (plate_w - span) / 2, -0.1])
      cube([3, span, t + 0.2]);
}

// Vented lid — screws into top of M2.5 standoffs above Pi
module pi_stack_cover() {
  difference() {
    cube([plate_l, plate_w, cover_t]);
    vent_slots(cover_t);
    pi_mount_holes(cover_t + 2, m25);
    // Cable notch (GPIO / ribbon toward front of car)
    translate([-0.1, plate_w / 2 - 12, cover_t - 1.6])
      cube([8, 24, 2]);
  }
}

// Bottom plate — Arduino on top face, standoff bosses below Pi corners
module pi_stack_base() {
  ard_l = 45;
  ard_w = 18;

  difference() {
    union() {
      cube([plate_l, plate_w, base_t]);
      for (dx = [-1, 1], dy = [-1, 1])
        translate([plate_l / 2 + dx * pi_hole_x / 2, plate_w / 2 + dy * pi_hole_y / 2, base_t])
          cylinder(h = boss_h, d = boss_d);
    }
    translate([plate_l / 2 - ard_l / 2, plate_w / 2 - ard_w / 2, base_t - 0.5])
      cube([ard_l, ard_w, 1.6]);
    pi_mount_holes(base_t + boss_h + 2, m25);
    for (dx = [8, plate_l - 8], dy = [8, plate_w - 8])
      translate([dx, dy, -0.1])
        cylinder(h = base_t + 2, d = m3);
    translate([plate_l / 2 - 18, -0.1, base_t - 0.1])
      cube([36, 6, 4]);
    for (sx = [plate_l / 2 - 20, plate_l / 2 + 8])
      translate([sx, plate_w / 2 - 1.5, -0.1])
        cylinder(h = base_t + 2, d = 2.2);
  }
}

if (PART == "cover") {
  pi_stack_cover();
} else {
  pi_stack_base();
}
