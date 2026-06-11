// WRO Future Engineers 2026 — shared chassis dimensions (mm)
// Edit here, re-render all parts.

// --- WRO limits ---
max_length = 300;
max_width  = 200;
max_height = 300;

// --- Wheel / geometry ---
wheel_dia     = 65;
wheel_width   = 26;
wheelbase     = 175;   // front-rear axle distance
track_width   = 135;   // left-right wheel centers
ground_clear  = 18;    // deck bottom to floor

// --- Deck ---
deck_length = 210;     // fits 220 mm print bed
deck_width  = 148;
deck_thick  = 4;

// --- Rear axle ---
axle_dia    = 6;
axle_length = track_width + 15;

// --- TT gear motor (typical yellow gearbox) ---
motor_hole_spacing = 16;  // M3 holes center-to-center along motor
motor_body_w       = 24;
motor_body_l       = 37;
motor_shaft_dia    = 5.8;

// --- Servo MG90S ---
servo_l = 23;
servo_w = 12.2;
servo_h = 22.8;
servo_horn_hole = 2.5;

// --- Pi 3B+ mounting (M2.5 standoffs, board 85×56) ---
pi_board_l = 85;
pi_board_w = 56;
pi_hole_x  = 58;   // mounting hole spacing lengthwise
pi_hole_y  = 49;

// --- Camera mast ---
cam_mast_height = 110;
cam_tilt_deg    = 12;
cam_base_x      = 155;  // from rear axle center along deck

// --- Battery 2S typical ---
bat_l = 70;
bat_w = 38;
bat_h = 22;

// --- Print ---
wall     = 1.2;  // perimeters ~0.4 nozzle × 3
eps      = 0.2;  // clearance fit
