/*
 * WRO Future Engineers — motor + steering controller
 * Protocol (115200 baud):
 *   T,<throttle -100..100> S,<steer -30..30>
 *   STOP
 *   PING  -> PONG
 *
 * Wiring (TB6612 example):
 *   D5,D6  -> Motor A (both rear wheels on one axle)
 *   D9,D10 -> Motor B (parallel to A if dual-motor same axle)
 *   D3     -> Servo steering
 */

#include <Servo.h>

const int PIN_MA1 = 5;
const int PIN_MA2 = 6;
const int PIN_MB1 = 9;
const int PIN_MB2 = 10;
const int PIN_SERVO = 3;

const int SERVO_CENTER = 90;
const int SERVO_PER_DEG = 1;  // tune per linkage

Servo steerServo;
String buffer;

void driveMotor(int pin1, int pin2, int speed) {
  speed = constrain(speed, -255, 255);
  if (speed >= 0) {
    analogWrite(pin1, speed);
    analogWrite(pin2, 0);
  } else {
    analogWrite(pin1, 0);
    analogWrite(pin2, -speed);
  }
}

void setThrottle(int pct) {
  int pwm = map(abs(pct), 0, 100, 0, 255);
  if (pct < 0) pwm = -pwm;
  driveMotor(PIN_MA1, PIN_MA2, pwm);
  driveMotor(PIN_MB1, PIN_MB2, pwm);
}

void setSteer(int deg) {
  deg = constrain(deg, -30, 30);
  steerServo.write(SERVO_CENTER + deg * SERVO_PER_DEG);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_MA1, OUTPUT);
  pinMode(PIN_MA2, OUTPUT);
  pinMode(PIN_MB1, OUTPUT);
  pinMode(PIN_MB2, OUTPUT);
  steerServo.attach(PIN_SERVO);
  setThrottle(0);
  setSteer(0);
}

void handleLine(const String &line) {
  if (line == "STOP") {
    setThrottle(0);
    return;
  }
  if (line == "PING") {
    Serial.println("PONG");
    return;
  }

  int tIdx = line.indexOf('T');
  int sIdx = line.indexOf('S');
  if (tIdx >= 0) {
    int comma = line.indexOf(',', tIdx);
    int end = sIdx > 0 ? sIdx : line.length();
    setThrottle(line.substring(comma + 1, end).toInt());
  }
  if (sIdx >= 0) {
  int comma = line.indexOf(',', sIdx);
    setSteer(line.substring(comma + 1).toInt());
  }
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      handleLine(buffer);
      buffer = "";
    } else if (c != '\r') {
      buffer += c;
    }
  }
}
