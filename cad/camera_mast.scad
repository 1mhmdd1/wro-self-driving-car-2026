// Camera mast — Pi camera v2 slot, 12° down tilt
include <chassis_params.scad>

$fn = 32;

base_w = 40;
base_l = 30;
mast_h = cam_mast_height;

module camera_mast() {
  difference() {
    union() {
      // Base flange
      cube([base_l, base_w, 4]);
      // Mast upright (tilted)
      translate([base_l / 2, base_w / 2, 4])
        rotate([cam_tilt_deg, 0, 0])
          translate([-6, -6, 0])
            cube([12, 12, mast_h]);
      // Camera platform
      translate([base_l / 2, base_w / 2, 4])
        rotate([cam_tilt_deg, 0, 0])
          translate([-12, -12, mast_h - 4])
            cube([24, 24, 4]);
    }
    // Pi camera board pocket ~25×24×9
    translate([base_l / 2, base_w / 2, 4])
      rotate([cam_tilt_deg, 0, 0])
        translate([-12.5, -12, mast_h - 13])
          cube([25, 24, 10]);
    // Mount holes in base
    for (dx = [6, base_l - 6], dy = [6, base_w - 6])
      translate([dx, dy, -0.1])
        cylinder(h = 6, d = 3.2);
    // Cable channel
    translate([base_l / 2 - 4, 4, 4])
      cube([8, 8, mast_h]);
  }
}

camera_mast();
