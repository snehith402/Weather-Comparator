import json
from datetime import datetime
from pathlib import Path
import requests

HISTORY_FILE = Path(__file__).resolve().parent / "history.json"


def get_city_weather(city_name: str):
    """Fetch live weather for a city using Open-Meteo's Geocoding and Forecast REST APIs."""
    geo_url = "https://geocoding-api.open-meteo.com/v1/search"
    geo_params = {"name": city_name, "count": 1, "language": "en", "format": "json"}

    try:
        geo_response = requests.get(geo_url, params=geo_params, timeout=10)
        geo_response.raise_for_status()
        geo_data = geo_response.json()
    except requests.RequestException as error:
        print(f"Network error while searching for '{city_name}': {error}")
        return None

    results = geo_data.get("results")
    if not results:
        print(f"City not found: '{city_name}'")
        return None

    location = results[0]
    latitude = location["latitude"]
    longitude = location["longitude"]
    resolved_name = f"{location['name']}, {location.get('country', '')}".strip(", ")

    weather_url = "https://api.open-meteo.com/v1/forecast"
    weather_params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m"
    }

    try:
        weather_response = requests.get(weather_url, params=weather_params, timeout=10)
        weather_response.raise_for_status()
        weather_data = weather_response.json()
    except requests.RequestException as error:
        print(f"Network error while fetching weather for '{resolved_name}': {error}")
        return None

    current = weather_data.get("current", {})
    return {
        "city": resolved_name,
        "temperature_c": current.get("temperature_2m"),
        "humidity_percent": current.get("relative_humidity_2m"),
        "wind_kmh": current.get("wind_speed_10m")
    }


def compare_cities(city_names: list[str]) -> list[dict]:
    """Fetch live weather for multiple cities and print a comparison summary."""
    results = []
    for name in city_names:
        clean_name = name.strip()
        if not clean_name:
            continue
        weather = get_city_weather(clean_name)
        if weather:
            results.append(weather)

    if not results:
        print("\nNo valid city data retrieved.")
        return []

    print("\n" + "=" * 62)
    print(f"{'City':<28} {'Temp (°C)':<12} {'Humidity':<12} {'Wind (km/h)'}")
    print("-" * 62)
    for item in results:
        print(
            f"{item['city']:<28} "
            f"{item['temperature_c']:<12} "
            f"{str(item['humidity_percent']) + '%':<12} "
            f"{item['wind_kmh']}"
        )
    print("=" * 62)

    if len(results) >= 2:
        hottest = max(results, key=lambda x: x["temperature_c"])
        coolest = min(results, key=lambda x: x["temperature_c"])
        diff = round(hottest["temperature_c"] - coolest["temperature_c"], 1)
        print(f"Hottest : {hottest['city']} ({hottest['temperature_c']}°C)")
        print(f"Coolest : {coolest['city']} ({coolest['temperature_c']}°C)")
        print(f"Difference: {diff}°C")

    return results


def save_to_history(results: list[dict]):
    """Append the latest comparison results with a timestamp to history.json."""
    if not results:
        return

    history = []
    if HISTORY_FILE.exists():
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as file:
                history = json.load(file)
        except (json.JSONDecodeError, OSError):
            history = []

    entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "cities": results
    }
    history.append(entry)

    with open(HISTORY_FILE, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=2)

    print(f"\nSaved comparison to {HISTORY_FILE.name} (Total saved runs: {len(history)})")


def view_history():
    """Read and display saved weather comparisons from history.json."""
    if not HISTORY_FILE.exists():
        print("\nNo history found yet. Run a comparison first!")
        return

    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            history = json.load(file)
    except (json.JSONDecodeError, OSError):
        print("\nCould not read history.json.")
        return

    if not history:
        print("\nHistory is empty.")
        return

    print(f"\n--- Saved Search History ({len(history)} runs) ---")
    for index, entry in enumerate(history, start=1):
        city_summary = ", ".join(
            f"{c['city']} ({c['temperature_c']}°C)" for c in entry.get("cities", [])
        )
        print(f"{index}. [{entry['timestamp']}] -> {city_summary}")


def main():
    while True:
        print("\n=== Live Weather & City Comparison Tool ===")
        print("1. Compare live weather for cities")
        print("2. View past search history")
        print("3. Exit")

        choice = input("Choose an option (1-3): ").strip()

        if choice == "1":
            raw_input = input("Enter cities separated by commas (e.g., Tirupati, Bengaluru, Chennai): ")
            cities = raw_input.split(",")
            results = compare_cities(cities)
            save_to_history(results)
        elif choice == "2":
            view_history()
        elif choice == "3":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")


if __name__ == "__main__":
    main()