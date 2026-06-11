// Poster layout — wheels OUTSIDE plate edges, parts connected
include <chassis_params.scad>

$fn = 80;

$vpr = [52, 0, 23];
$vpd = 600;
$vpt = [105, 74, 50];

wheel_r = wheel_dia / 2;
rear_x = 40;
front_x = rear_x + wheelbase;

// Deck plates (narrow band in center)
py0 = 34;
py1 = deck_width - 34;
px0 = 20;
px1 = deck_length - 20;

// Wheel centers from track_width (135 mm) — slight tire overlap at plate edge
wy_left  = deck_width / 2 - track_width / 2;
wy_right = deck_width / 2 + track_width / 2;

plate_t = 5;
gap_h = 28;
z_lo = 28;
z_gap = z_lo + plate_t;
z_hi = z_gap + gap_h;
z_top = z_hi + plate_t;

// Top-deck layout (X = forward):  REAR battery  |  MID Pi stack  |  FRONT camera
bat_x0 = px0 + 6;
bat_x1 = bat_x0 + bat_w;
stack_x0 = bat_x1 + 10;
stack_y0 = deck_width / 2 - pi_board_w / 2;
stack_x1 = stack_x0 + pi_board_l;
cam_base_l = 22;
cam_base_w = 28;
cam_x0 = px1 - cam_base_l;
cam_y0 = deck_width / 2 - cam_base_w / 2;

module wheel() {
  rotate([90, 0, 0]) {
    color([0.04, 0.04, 0.04])
      cylinder(h = 24, d = wheel_dia, center = true);
    color([0.5, 0.52, 0.55])
      cylinder(h = 16, d = 42, center = true);
  }
}

module wheel_at(ax, wy) {
  translate([ax, wy, wheel_r])
    wheel();
}

module two_plates() {
  color([0.06, 0.06, 0.08])
    translate([px0, py0, z_lo])
      cube([px1 - px0, py1 - py0, plate_t]);

  color([0.38, 0.38, 0.42])
  for (x = [px0 + 14, px1 - 14], y = [py0 + 12, py1 - 12])
    translate([x, y, z_gap])
      cylinder(h = gap_h, d = 9);

  color([0.07, 0.07, 0.09])
    translate([px0, py0, z_hi])
      cube([px1 - px0, py1 - py0, plate_t]);
}

module gap_parts() {
  color([0.65, 0.67, 0.72])
    translate([rear_x + 8, deck_width / 2, z_gap + 9])
      rotate([90, 0, 0])
        cylinder(h = 44, d = 20, center = true);

  color([0.95, 0.4, 0.05])
    translate([front_x - 20, deck_width / 2 - 11, z_gap + 2])
      cube([16, 22, gap_h - 4]);
}

// Pi + Arduino stack — ONE column, all boards FLAT (thin axis = Z)
// Arduino (blue) → standoffs → Pi (green) → vent cover (black slots)
module stack_on_deck() {
  ox = stack_x0;
  oy = stack_y0;
  z0 = z_top;
  ard_x = ox + (pi_board_l - 45) / 2;
  ard_y = oy + (pi_board_w - 18) / 2;

  color([0.12, 0.34, 0.76])
    translate([ard_x, ard_y, z0])
      cube([45, 18, 3]);

  color([0.44, 0.44, 0.47])
  for (dx = [5, 38], dy = [5, 12])
    translate([ard_x + dx, ard_y + dy, z0 + 3])
      cylinder(h = 10, d = 5);

  color([0.1, 0.48, 0.22])
    translate([ox, oy, z0 + 13])
      cube([pi_board_l, pi_board_w, 3]);

  color([0.09, 0.09, 0.11])
    translate([ox - 2, oy - 2, z0 + 16])
    difference() {
      cube([pi_board_l + 4, pi_board_w + 4, 3]);
      for (i = [0:9])
        translate([4 + i * 8, 2, -0.1])
          cube([3, pi_board_w, 4]);
    }
}

module battery_on_deck() {
  color([0.55, 0.12, 0.72])
    translate([bat_x0, deck_width / 2 - bat_l / 2, z_top])
      cube([bat_w, bat_l, bat_h]);
}

// L-bracket at front bumper: foot on deck, mast + camera at +X (nose)
module camera_on_deck() {
  bz = z_top;

  color([0.07, 0.07, 0.09])
    translate([cam_x0, cam_y0, bz])
    union() {
      cube([cam_base_l, cam_base_w, 5]);
      translate([cam_base_l - 5, cam_base_w / 2 - 4, 5])
        cube([5, 8, 46]);
      translate([cam_base_l - 5, cam_base_w / 2 - 7, 49])
        rotate([cam_tilt_deg, 0, 0])
        union() {
          cube([20, 14, 4]);
          color([0.02, 0.02, 0.02])
            translate([2, 2, 4])
              cube([16, 10, 6]);
        }
    }
}

module car() {
  color([0.88, 0.88, 0.9])
    translate([-5, -40, -0.5])
      cube([deck_length + 10, deck_width + 80, 1]);

  wheel_at(rear_x, wy_left);
  wheel_at(rear_x, wy_right);
  wheel_at(front_x, wy_left);
  wheel_at(front_x, wy_right);

  two_plates();
  gap_parts();
  stack_on_deck();
  battery_on_deck();
  camera_on_deck();
}

car();

echo("LEFT wheel y=", wy_left, " RIGHT wheel y=", wy_right);
echo("Plate y=", py0, " to ", py1, " — wheels must be OUTSIDE this range");
echo("Battery x=", bat_x0, "-", bat_x1, "  Pi stack x=", stack_x0, "-", stack_x1, "  Camera x=", cam_x0, "-", px1);
