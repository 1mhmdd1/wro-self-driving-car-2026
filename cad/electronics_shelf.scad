// Shelf for Pi 3B+ (standoffs already on deck — this is optional cable tray)
include <chassis_params.scad>

$fn = 24;

module electronics_shelf() {
  difference() {
    union() {
      cube([pi_board_l + 10, pi_board_w + 10, 3]);
      translate([5, 5, 3])
        cube([4, pi_board_w, 8]);
      translate([pi_board_l + 1, 5, 3])
        cube([4, pi_board_w, 8]);
    }
    translate([5, 5, -0.1])
      cube([pi_board_l, pi_board_w, 4]);
  }
}

electronics_shelf();
