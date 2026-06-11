include <chassis_params.scad>

$fn = 24;

module battery_tray() {
  wall_h = 12;
  difference() {
  union() {
    cube([bat_l + 8, bat_w + 8, 3]);
    translate([0, 0, 3])
      difference() {
        cube([bat_l + 8, bat_w + 8, wall_h]);
        translate([4, 4, -0.1])
          cube([bat_l, bat_w, wall_h + 2]);
      }
  }
  // Strap slot
  translate([-0.1, (bat_w + 8) / 2 - 4, 3])
    cube([bat_l + 10, 8, 6]);
  // Deck mount
  for (dx = [6, bat_l + 2], dy = [6, bat_w + 2])
    translate([dx, dy, -0.1])
      cylinder(h = 4, d = 3.2);
  }
}

battery_tray();
