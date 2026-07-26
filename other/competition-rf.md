# Competition RF policy

During scored rounds, the vehicle must not use wireless control. We disable radios on the Raspberry Pi before each official run.

```bash
sudo rfkill block wifi
sudo rfkill block bluetooth
rfkill list   # both should show Soft blocked: yes
```

Re-enable after the round if needed for practice sync:

```bash
sudo rfkill unblock wifi
sudo rfkill unblock bluetooth
```

START is a **wired** GPIO button (BCM 17). Drive and sensors are wired only.
