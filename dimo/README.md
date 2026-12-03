# DIMO OBD2 app

A small command-line app that reads live data from your OBD2 device through
the [DIMO](https://dimo.org) network: speed, odometer, RPM, coolant temp,
engine load, fuel level, battery voltage and outside temperature.

## Setup

1. Create a developer license at the DIMO Developer Console (console.dimo.org).
   Note the **Client ID**, add a **redirect URI / domain**, and generate an **API key**.
2. In the DIMO mobile app, share your vehicle with your developer license.
3. Install and configure:

   ```bash
   cd dimo
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env   # then fill in your values
   ```

## Use

```bash
python app.py                 # list vehicles shared with you (shows token IDs)
python app.py 12345           # latest readings for vehicle 12345
python app.py 12345 --watch 30   # refresh every 30 seconds
```

To show different readings, edit the `SIGNALS` dict at the top of `app.py`.
Available signal names are listed in the Telemetry API playground at
https://telemetry-api.dimo.zone/.
