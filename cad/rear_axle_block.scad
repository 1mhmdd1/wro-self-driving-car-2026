// Rear axle bearing/support block — print 2
// Holds a 6 mm rear axle. Use a real steel rod for the axle.
include <chassis_params.scad>

$fn = 32;

block_l = 24;
block_w = 18;
block_h = 18;
mount_hole_d = 3.2;

module rear_axle_block() {
  difference() {
    cube([block_l, block_w, block_h]);

    // 6 mm axle bore, with small clearance.
    translate([block_l / 2, block_w / 2, block_h / 2])
      rotate([0, 90, 0])
        cylinder(h = block_l + 2, d = axle_dia + 0.6, center = true);

    // M3 mounting holes down into the deck.
    for (x = [6, block_l - 6])
      translate([x, block_w / 2, -0.1])
        cylinder(h = block_h + 2, d = mount_hole_d);
  }
}

rear_axle_block();
