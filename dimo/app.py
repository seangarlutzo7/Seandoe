"""Read live data from an OBD2 device connected to DIMO.

Usage:
    python app.py              # list vehicles shared with your developer license
    python app.py <token_id>   # show latest signals for one vehicle
    python app.py <token_id> --watch 30   # refresh every 30 seconds
"""

import argparse
import os
import sys
import time

from dimo import DIMO

try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
except ImportError:
    pass

# Signal name -> (label, unit). Edit this list to show more or fewer signals.
# Names come from the DIMO Telemetry API (https://telemetry-api.dimo.zone/).
SIGNALS = {
    "speed": ("Speed", "km/h"),
    "powertrainTransmissionTravelledDistance": ("Odometer", "km"),
    "powertrainCombustionEngineSpeed": ("Engine RPM", "rpm"),
    "powertrainCombustionEngineECT": ("Coolant temp", "°C"),
    "obdEngineLoad": ("Engine load", "%"),
    "powertrainFuelSystemRelativeLevel": ("Fuel level", "%"),
    "lowVoltageBatteryCurrentVoltage": ("Battery", "V"),
    "exteriorAirTemperature": ("Outside temp", "°C"),
}


def env(name, required=True):
    value = os.getenv(name, "").strip()
    if required and not value:
        sys.exit(f"Missing {name}. Copy .env.example to .env and fill it in.")
    return value


def developer_jwt(dimo):
    auth = dimo.auth.get_dev_jwt(
        client_id=env("DIMO_CLIENT_ID"),
        domain=env("DIMO_DOMAIN"),
        private_key=env("DIMO_API_KEY"),
    )
    return auth["access_token"]


def list_vehicles(dimo):
    query = f"""
    query {{
      vehicles(first: 50, filterBy: {{ privileged: "{env('DIMO_CLIENT_ID')}" }}) {{
        totalCount
        nodes {{ tokenId definition {{ make model year }} }}
      }}
    }}
    """
    result = dimo.identity.query(query=query)
    vehicles = result["data"]["vehicles"]
    if not vehicles["totalCount"]:
        print("No vehicles shared with this developer license yet.")
        print("Share your car with your app via the DIMO mobile app / login flow.")
        return
    print(f"{vehicles['totalCount']} vehicle(s) shared with you:\n")
    for v in vehicles["nodes"]:
        d = v.get("definition") or {}
        print(f"  token {v['tokenId']:>8}  {d.get('year', '')} {d.get('make', '')} {d.get('model', '')}")
    print("\nRun: python app.py <token_id>")


def latest_signals(dimo, dev_jwt, token_id):
    vehicle_jwt = dimo.token_exchange.exchange(
        developer_jwt=dev_jwt, token_id=str(token_id)
    )["token"]
    fields = "\n".join(f"{name} {{ value timestamp }}" for name in SIGNALS)
    query = f"""
    query {{
      signalsLatest(tokenId: {int(token_id)}) {{
        lastSeen
        {fields}
      }}
    }}
    """
    result = dimo.telemetry.query(vehicle_jwt=vehicle_jwt, query=query)
    if result.get("errors"):
        sys.exit(f"Telemetry API error: {result['errors']}")
    return result["data"]["signalsLatest"]


def print_signals(token_id, data):
    print(f"\nVehicle {token_id} — last seen {data.get('lastSeen') or 'never'}")
    print("-" * 50)
    for name, (label, unit) in SIGNALS.items():
        sig = data.get(name)
        if sig and sig.get("value") is not None:
            print(f"  {label:<14} {sig['value']:>10.1f} {unit:<5} ({sig['timestamp']})")
        else:
            print(f"  {label:<14} {'—':>10}")


def main():
    parser = argparse.ArgumentParser(description="DIMO OBD2 dashboard")
    parser.add_argument("token_id", nargs="?", default=os.getenv("DIMO_VEHICLE_TOKEN_ID"))
    parser.add_argument("--watch", type=int, metavar="SECONDS", help="refresh interval")
    args = parser.parse_args()

    dimo = DIMO(os.getenv("DIMO_ENV", "Production"))
    if not args.token_id:
        list_vehicles(dimo)
        return

    dev_jwt = developer_jwt(dimo)
    while True:
        print_signals(args.token_id, latest_signals(dimo, dev_jwt, args.token_id))
        if not args.watch:
            break
        time.sleep(args.watch)


if __name__ == "__main__":
    main()
