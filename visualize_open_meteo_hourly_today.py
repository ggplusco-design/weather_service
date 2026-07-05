from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from open_meteo_hourly_today import fetch_hourly_weather


def points_to_svg_path(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def scale(value: float, source_min: float, source_max: float, target_min: float, target_max: float) -> float:
    if source_max == source_min:
        return (target_min + target_max) / 2
    ratio = (value - source_min) / (source_max - source_min)
    return target_min + ratio * (target_max - target_min)


def build_weather_svg(data: dict) -> str:
    hourly = data["hourly"]
    times = [datetime.fromisoformat(value) for value in hourly["time"]]
    temperatures = hourly["temperature_2m"]
    rain_probabilities = hourly["precipitation_probability"]
    precipitations = hourly["precipitation"]

    width = 980
    height = 560
    left = 70
    right = 40
    top = 70
    bottom = 90
    chart_width = width - left - right
    chart_height = height - top - bottom
    y_bottom = top + chart_height

    min_temp = min(temperatures)
    max_temp = max(temperatures)
    temp_padding = max(1.0, (max_temp - min_temp) * 0.15)
    temp_min = min_temp - temp_padding
    temp_max = max_temp + temp_padding

    x_positions = [
        scale(index, 0, len(times) - 1, left, left + chart_width)
        for index in range(len(times))
    ]
    temp_points = [
        (
            x_positions[index],
            scale(temperatures[index], temp_min, temp_max, y_bottom, top),
        )
        for index in range(len(times))
    ]

    bar_width = max(10, chart_width / len(times) * 0.55)
    rain_bars = []
    for index, probability in enumerate(rain_probabilities):
        bar_height = scale(probability, 0, 100, 0, chart_height)
        x = x_positions[index] - bar_width / 2
        y = y_bottom - bar_height
        rain_bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" '
            f'height="{bar_height:.1f}" fill="#9cc9ff" opacity="0.65" />'
        )

    x_labels = []
    for index, moment in enumerate(times):
        if index % 3 == 0 or index == len(times) - 1:
            x_labels.append(
                f'<text x="{x_positions[index]:.1f}" y="{height - 48}" '
                f'text-anchor="middle" class="axis-label">{moment:%H:%M}</text>'
            )

    temp_ticks = []
    for step in range(5):
        value = temp_min + (temp_max - temp_min) * step / 4
        y = scale(value, temp_min, temp_max, y_bottom, top)
        temp_ticks.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" '
            f'class="grid" />'
            f'<text x="{left - 12}" y="{y + 4:.1f}" text-anchor="end" '
            f'class="axis-label">{value:.1f}°C</text>'
        )

    rain_ticks = []
    for value in [0, 25, 50, 75, 100]:
        y = scale(value, 0, 100, y_bottom, top)
        rain_ticks.append(
            f'<text x="{width - right + 10}" y="{y + 4:.1f}" '
            f'class="axis-label">{value}%</text>'
        )

    circles = []
    for index, (x, y) in enumerate(temp_points):
        circles.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" fill="#e6533c">'
            f'<title>{times[index]:%H:%M} / {temperatures[index]:.1f}°C / '
            f'강수확률 {rain_probabilities[index]}% / 강수량 {precipitations[index]}mm</title>'
            f"</circle>"
        )

    date_label = times[0].strftime("%Y-%m-%d")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <style>
    .title {{ font: 700 24px 'Malgun Gothic', Arial, sans-serif; fill: #1f2933; }}
    .subtitle {{ font: 14px 'Malgun Gothic', Arial, sans-serif; fill: #52606d; }}
    .axis-label {{ font: 12px 'Malgun Gothic', Arial, sans-serif; fill: #52606d; }}
    .legend {{ font: 13px 'Malgun Gothic', Arial, sans-serif; fill: #323f4b; }}
    .grid {{ stroke: #e4e7eb; stroke-width: 1; }}
    .axis {{ stroke: #9aa5b1; stroke-width: 1.2; }}
  </style>
  <rect width="100%" height="100%" fill="#ffffff" />
  <text x="{left}" y="34" class="title">오늘 시간별 날씨</text>
  <text x="{left}" y="56" class="subtitle">서울 기준 · {date_label} · Open-Meteo API</text>

  {''.join(temp_ticks)}
  <line x1="{left}" y1="{top}" x2="{left}" y2="{y_bottom}" class="axis" />
  <line x1="{left}" y1="{y_bottom}" x2="{width - right}" y2="{y_bottom}" class="axis" />
  <line x1="{width - right}" y1="{top}" x2="{width - right}" y2="{y_bottom}" class="axis" />
  {''.join(rain_ticks)}

  {''.join(rain_bars)}
  <polyline points="{points_to_svg_path(temp_points)}" fill="none" stroke="#e6533c" stroke-width="3" />
  {''.join(circles)}
  {''.join(x_labels)}

  <rect x="{left}" y="{height - 28}" width="14" height="14" fill="#9cc9ff" opacity="0.65" />
  <text x="{left + 22}" y="{height - 16}" class="legend">강수확률</text>
  <line x1="{left + 104}" y1="{height - 21}" x2="{left + 134}" y2="{height - 21}" stroke="#e6533c" stroke-width="3" />
  <circle cx="{left + 119}" cy="{height - 21}" r="3.5" fill="#e6533c" />
  <text x="{left + 144}" y="{height - 16}" class="legend">기온</text>
  <text x="{left}" y="{height - 64}" class="axis-label">시간</text>
  <text x="{left - 48}" y="{top - 10}" class="axis-label">기온</text>
  <text x="{width - right - 46}" y="{top - 10}" class="axis-label">강수확률</text>
</svg>
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Open-Meteo 시간별 날씨 데이터를 SVG 그래프로 저장합니다."
    )
    parser.add_argument("--latitude", type=float, default=37.5665, help="위도")
    parser.add_argument("--longitude", type=float, default=126.9780, help="경도")
    parser.add_argument("--timezone", default="Asia/Seoul", help="시간대")
    parser.add_argument(
        "--output",
        default="open_meteo_hourly_today.svg",
        help="저장할 SVG 파일 경로",
    )
    args = parser.parse_args()

    weather_data = fetch_hourly_weather(
        latitude=args.latitude,
        longitude=args.longitude,
        timezone=args.timezone,
    )
    output_path = Path(args.output)
    output_path.write_text(build_weather_svg(weather_data), encoding="utf-8")
    print(f"그래프 저장 완료: {output_path.resolve()}")


if __name__ == "__main__":
    main()
