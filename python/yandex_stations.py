import argparse
import csv
import os
import sys

import requests

API_URL = "https://api.rasp.yandex.net/v3.0/stations_list/"

CSV_FIELDS = [
    "country_nm",
    "settlement_nm",
    "station_nm",
    "direction",
    "yandex_cd",
    "station_type",
    "transport_type",
    "long",
    "lat",
]


def fetch_stations_list(api_key: str) -> dict:
    """Запрашивает полный список станций у API Яндекс.Расписаний."""
    params = {
        "apikey": api_key,
        "lang": "ru_RU",
        "format": "json",
    }
    response = requests.get(API_URL, params=params, timeout=180)
    response.raise_for_status()
    return response.json()


def iter_station_rows(data: dict):
    """
    Разворачивает иерархию countries -> regions -> settlements -> stations
    в плоские строки-словари под структуру CSV_FIELDS.
    """
    for country in data.get("countries", []):
        country_nm = country.get("title")
        for region in country.get("regions", []):
            for settlement in region.get("settlements", []):
                settlement_nm = settlement.get("title")
                for station in settlement.get("stations", []):
                    codes = station.get("codes", {}) or {}
                    yield {
                        "country_nm": country_nm,
                        "settlement_nm": settlement_nm,
                        "station_nm": station.get("title"),
                        "direction": station.get("direction"),
                        "yandex_cd": codes.get("yandex_code"),
                        "station_type": station.get("station_type"),
                        "transport_type": station.get("transport_type"),
                        "long": station.get("longitude"),
                        "lat": station.get("latitude"),
                    }


def save_to_csv(rows, output_path: str) -> int:
    """Сохраняет строки в CSV. Возвращает количество записанных строк."""
    count = 0
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
            count += 1
    return count


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Скачивает список станций Яндекс.Расписаний и сохраняет в CSV."
    )
    parser.add_argument(
        "--apikey",
        default=os.environ.get("YANDEX_RASP_API_KEY"),
        help="API-ключ Яндекс.Расписаний (по умолчанию из переменной "
             "окружения YANDEX_RASP_API_KEY).",
    )
    parser.add_argument(
        "--output",
        default="stations.csv",
        help="Путь к итоговому CSV-файлу (по умолчанию stations.csv).",
    )
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)

    if not args.apikey:
        print(
            "Ошибка: не задан API-ключ. Укажите его через --apikey "
            "или переменную окружения YANDEX_RASP_API_KEY.",
            file=sys.stderr,
        )
        return 1

    print("Запрашиваю список станций у API Яндекс.Расписаний...")
    data = fetch_stations_list(args.apikey)

    print(f"Записываю данные в {args.output} ...")
    written = save_to_csv(iter_station_rows(data), args.output)

    print(f"Готово. Сохранено станций: {written}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
