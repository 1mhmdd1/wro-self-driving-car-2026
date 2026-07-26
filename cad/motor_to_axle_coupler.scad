// Motor-to-axle coupler — test-print part
// Prefer a metal coupler or GT2 belt/pulley for final reliability.
include <chassis_params.scad>

$fn = 40;

coupler_l = 28;
coupler_d = 14;
motor_bore_d = motor_shaft_dia + 0.3;
axle_bore_d = axle_dia + 0.3;
set_screw_d = 2.2; // pilot hole for M2 screw, drill/tap after printing

module motor_to_axle_coupler() {
  difference() {
    cylinder(h = coupler_l, d = coupler_d);

    // Motor shaft side.
    translate([0, 0, -0.1])
      cylinder(h = coupler_l / 2 + 0.2, d = motor_bore_d);

    // Axle side.
    translate([0, 0, coupler_l / 2])
      cylinder(h = coupler_l / 2 + 0.2, d = axle_bore_d);

    // Side set-screw pilot holes.
    for (z = [coupler_l * 0.25, coupler_l * 0.75])
      translate([0, 0, z])
        rotate([90, 0, 0])
          cylinder(h = coupler_d + 2, d = set_screw_d, center = true);
  }
}

motor_to_axle_coupler();
