from __future__ import annotations

import argparse
import json
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import urlopen


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def fetch_hourly_weather(latitude: float, longitude: float, timezone: str) -> dict:
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": timezone,
        "forecast_days": 1,
        "hourly": ",".join(
            [
                "temperature_2m",
                "relative_humidity_2m",
                "precipitation_probability",
                "precipitation",
                "weather_code",
                "wind_speed_10m",
            ]
        ),
    }

    url = f"{OPEN_METEO_URL}?{urlencode(params)}"
    with urlopen(url, timeout=15) as response:
        return json.loads(response.read().decode("utf-8"))


def print_hourly_weather(data: dict) -> None:
    hourly = data["hourly"]
    units = data.get("hourly_units", {})

    times = hourly["time"]
    temperatures = hourly["temperature_2m"]
    humidities = hourly["relative_humidity_2m"]
    rain_probabilities = hourly["precipitation_probability"]
    precipitations = hourly["precipitation"]
    wind_speeds = hourly["wind_speed_10m"]

    print("오늘 1시간 간격 날씨")
    print("-" * 72)
    print("시간                기온     습도   강수확률   강수량   풍속")
    print("-" * 72)

    for index, raw_time in enumerate(times):
        time_label = datetime.fromisoformat(raw_time).strftime("%Y-%m-%d %H:%M")
        print(
            f"{time_label}  "
            f"{temperatures[index]:>5}{units.get('temperature_2m', '°C'):4} "
            f"{humidities[index]:>3}{units.get('relative_humidity_2m', '%'):4} "
            f"{rain_probabilities[index]:>5}{units.get('precipitation_probability', '%'):6} "
            f"{precipitations[index]:>5}{units.get('precipitation', 'mm'):5} "
            f"{wind_speeds[index]:>5}{units.get('wind_speed_10m', 'km/h')}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Open-Meteo API로 오늘 날씨를 1시간 간격으로 조회합니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    parser.add_argument("--timezone", default="Asia/Seoul", help="시간대")
    args = parser.parse_args()

    weather_data = fetch_hourly_weather(
        latitude=args.latitude,
        longitude=args.longitude,
        timezone=args.timezone,
    )
    print_hourly_weather(weather_data)


if __name__ == "__main__":
    main()
