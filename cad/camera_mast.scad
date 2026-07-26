// Camera mast for Raspberry Pi Camera Module 2 (IMX219)
// Holds the official 25 x 23.86 mm board with M2 hole pattern.
// Mast ~110 mm above top plate, ~12° down tilt (pillar + track view).
//
// Print upright (base on bed), PETG or PLA, 0.2 mm layers, 3 walls, 20% infill.
// Fasten camera with 4x M2x6–8 screws (or M2 heat-set inserts).
// Bolt base to chassis with 4x M3.

include <chassis_params.scad>

$fn = 48;

// --- Mast / base ---
base_l = 36;
base_w = 44;
base_h = 4;
mast_w = 14;
mast_d = 14;
mast_h = cam_mast_height;   // 110 mm above deck (from chassis_params)
tilt = cam_tilt_deg;        // 12°

// --- Camera Module 2 mechanical (official) ---
cam_w = 25.0;       // PCB width (X, across car)
cam_h = 23.86;      // PCB height (Y, along cable→lens)
cam_t = 1.2;        // PCB thickness (approx)
lens_od = 9.0;      // lens barrel clearance hole
hole_dx = 21.0;     // M2 hole centers across width
hole_dy = 12.5;     // M2 hole centers along height
m2_clear = 2.3;     // through-hole for M2 screw
m2_tap = 1.8;       // optional self-tap into plastic (unused if using clear)

clear = eps;        // board pocket clearance from chassis_params
pocket_extra = 0.35;

holder_wall = 2.0;
holder_back = 3.0;
holder_lip = 1.2;
ribbon_w = 18;   // flat CSI ribbon width clearance
ribbon_t = 2.5;  // ribbon thickness + bend room

module mast_frame() {
  // Base flange
  cube([base_l, base_w, base_h]);

  // Tilted mast + camera cradle (origin at base top center)
  translate([base_l / 2, base_w / 2, base_h])
    // Negative X rotation tips mast TOP toward +Y (car FRONT) so the
    // camera looks ahead and slightly down at the track.
    rotate([-tilt, 0, 0]) {
      // upright column
      translate([-mast_d / 2, -mast_w / 2, 0])
        cube([mast_d, mast_w, mast_h]);

      // camera cradle at top (lens faces +Y = forward when mounted)
      translate([0, mast_w / 2 + holder_back / 2, mast_h - cam_h / 2 - 2])
        camera_cradle();
    }
}

module camera_cradle() {
  // Local cradle coords:
  //  X = left/right across board width
  //  Y = depth (back plate → lens out toward +Y)
  //  Z = up the board (cable end low, lens end high)
  bw = cam_w + 2 * holder_wall;
  bh = cam_h + 2 * holder_wall;
  bd = holder_back + cam_t + 2.5;

  difference() {
    // outer shell
    translate([-bw / 2, -holder_back, -bh / 2])
      cube([bw, bd, bh]);

    // PCB pocket (board sits against back plate)
    translate([
      -(cam_w + pocket_extra) / 2,
      0.05,
      -(cam_h + pocket_extra) / 2
    ])
      cube([cam_w + pocket_extra, cam_t + 1.6, cam_h + pocket_extra]);

    // front opening so lens / sensor can see out
    translate([-(cam_w - 2) / 2, holder_back * 0.2, -(cam_h - 3) / 2])
      cube([cam_w - 2, bd, cam_h - 3]);

    // lens clearance cylinder (Module 2 lens is toward the top of the PCB)
    // Official board: lens center is offset toward the non-cable edge.
    translate([0, cam_t + 0.5, 3.0])
      rotate([90, 0, 0])
        cylinder(h = bd + 2, d = lens_od + 1.5, center = true);

    // CSI ribbon exit — slot through BACK wall at connector end of Module 2
    // (bottom of board, opposite lens). Ribbon bends down toward mast rear.
    translate([-ribbon_w / 2, -holder_back - 1.2, -bh / 2 + 0.5])
      cube([ribbon_w, holder_back + 2.5, 12]);

    // relief pocket behind connector so ribbon can bend without kinking
    translate([
      -(cam_w + 4) / 2,
      -holder_back - 0.5,
      -bh / 2 - 0.5
    ])
      cube([cam_w + 4, 4, 14]);

    // M2 mounting holes (21.0 x 12.5 mm centers)
    for (sx = [-1, 1], sy = [-1, 1])
      translate([sx * hole_dx / 2, -0.1, sy * hole_dy / 2])
        rotate([-90, 0, 0])
          cylinder(h = holder_back + 2, d = m2_clear);

    // small side notches to press board in / out
    for (sx = [-1, 1])
      translate([sx * (bw / 2 - 0.6), cam_t * 0.3, -4])
        cube([2, 3, 8], center = true);
  }

  // thin retaining lips on the front edges (keep PCB from falling forward)
  for (sx = [-1, 1])
    translate([sx * (cam_w / 2 - 0.2), cam_t + 0.2, -cam_h / 2 + 2])
      cube([holder_lip, 1.0, cam_h - 6], center = true);
}

module base_holes() {
  for (dx = [7, base_l - 7], dy = [7, base_w - 7])
    translate([dx, dy, -0.1])
      cylinder(h = base_h + 1, d = 3.2);
}

module cable_channel() {
  // Vertical ribbon path: cradle back → down rear face of mast → out at base
  translate([base_l / 2, base_w / 2, base_h])
    rotate([-tilt, 0, 0])
      union() {
        // upper duct under camera cradle (connects to back-wall slot)
        translate([-ribbon_w / 2, -mast_w / 2 - ribbon_t, mast_h - 28])
          cube([ribbon_w, ribbon_t + mast_w / 2 + 4, 30]);
        // main channel down back of mast column
        translate([-6, -mast_w / 2 - ribbon_t, 0])
          cube([12, ribbon_t + 2, mast_h - 8]);
        // exit notch at base for ribbon to reach Pi
        translate([-8, -mast_w / 2 - 3, -0.1])
          cube([16, 8, base_h + 6]);
      }
}

module camera_mast() {
  difference() {
    mast_frame();
    base_holes();
    cable_channel();
  }
}

camera_mast();
