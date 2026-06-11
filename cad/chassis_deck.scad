// Main chassis deck — export: chassis_deck.stl
include <chassis_params.scad>

$fn = 32;

rear_axle_y = deck_width / 2;
front_axle_y = rear_axle_y;
rear_axle_x  = 40;
front_axle_x = rear_axle_x + wheelbase;

module deck_plate() {
  difference() {
    union() {
      cube([deck_length, deck_width, deck_thick]);
      // Pi standoff bosses (M2.5 insert or screw into plastic)
      pi_cx = rear_axle_x + 85;
      pi_cy = rear_axle_y - 10;
      for (dx = [-1, 1], dy = [-1, 1])
        translate([pi_cx + dx * pi_hole_x / 2, pi_cy + dy * pi_hole_y / 2, deck_thick])
          cylinder(h = 6, d = 6);
    }
    // Pi board pocket (optional shallow relief)
    translate([rear_axle_x + 42, rear_axle_y - 38, deck_thick - 0.5])
      cube([pi_board_l + 2, pi_board_w + 2, 1.5]);
    // Switch cutout (panel mount ~20×13)
    translate([8, deck_width - 28, -0.1])
      cube([20, 13, deck_thick + 2]);
    // Start button 12 mm hole
    translate([32, deck_width - 22, -0.1])
      cylinder(h = deck_thick + 2, d = 12);
    // Rear axle groove underside
    translate([rear_axle_x, rear_axle_y, -0.1])
      rotate([0, 90, 0])
        cylinder(h = deck_length, d = axle_dia + 1, center = false);
    // Front axle clearance slot
    translate([front_axle_x - 5, front_axle_y - 8, -0.1])
      cube([10, 16, deck_thick + 2]);
    // M3 motor mount holes (rear left motor) — adjust after test print
    for (mx = [0, motor_hole_spacing])
      translate([rear_axle_x - 25 + mx, rear_axle_y - track_width / 2 + 5, -0.1])
        cylinder(h = deck_thick + 2, d = 3.2);
    for (mx = [0, motor_hole_spacing])
      translate([rear_axle_x - 25 + mx, rear_axle_y + track_width / 2 - 5, -0.1])
        cylinder(h = deck_thick + 2, d = 3.2);
    // Vent slots under electronics
    for (i = [0:4])
      translate([100 + i * 18, 20, deck_thick - 0.1])
        cube([10, 30, 2]);
  }
}

deck_plate();
