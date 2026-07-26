// WRO 2026 Future Engineers traffic-sign pillar
// Official outside size: 50 × 50 × 100 mm
// Print this same model in RED and GREEN filament (or paint it).

pillar_w = 50;
pillar_h = 100;
wall = 2;
bottom = 2.4;

// Hollow and open at the top to reduce filament and avoid bridging.
// Set to false if a solid practice obstacle is preferred.
HOLLOW = true;

module practice_pillar() {
  if (HOLLOW) {
    difference() {
      cube([pillar_w, pillar_w, pillar_h]);
      translate([wall, wall, bottom])
        cube([
          pillar_w - 2 * wall,
          pillar_w - 2 * wall,
          pillar_h - bottom + 0.1
        ]);
    }
  } else {
    cube([pillar_w, pillar_w, pillar_h]);
  }
}

practice_pillar();
