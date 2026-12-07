UKRAINE_REGIONS = {
    "01": {"code": "01", "name": "Автономна Республіка Крим", "alt_names": ["Крим", "АРК"]},
    "02": {"code": "02", "name": "Вінницька область", "alt_names": ["Вінницька"]},
    "03": {"code": "03", "name": "Волинська область", "alt_names": ["Волинська"]},
    "04": {"code": "04", "name": "Дніпропетровська область", "alt_names": ["Дніпропетровська", "Дніпро"]},
    "05": {"code": "05", "name": "Донецька область", "alt_names": ["Донецька"]},
    "06": {"code": "06", "name": "Житомирська область", "alt_names": ["Житомирська"]},
    "07": {"code": "07", "name": "Закарпатська область", "alt_names": ["Закарпатська"]},
    "08": {"code": "08", "name": "Запорізька область", "alt_names": ["Запорізька"]},
    "09": {"code": "09", "name": "Івано-Франківська область", "alt_names": ["Івано-Франківська"]},
    "10": {"code": "10", "name": "Київська область", "alt_names": ["Київська"]},
    "11": {"code": "11", "name": "Кіровоградська область", "alt_names": ["Кіровоградська", "Кропивницька"]},
    "12": {"code": "12", "name": "Луганська область", "alt_names": ["Луганська"]},
    "13": {"code": "13", "name": "Львівська область", "alt_names": ["Львівська"]},
    "14": {"code": "14", "name": "Миколаївська область", "alt_names": ["Миколаївська"]},
    "15": {"code": "15", "name": "Одеська область", "alt_names": ["Одеська"]},
    "16": {"code": "16", "name": "Полтавська область", "alt_names": ["Полтавська"]},
    "17": {"code": "17", "name": "Рівненська область", "alt_names": ["Рівненська"]},
    "18": {"code": "18", "name": "Сумська область", "alt_names": ["Сумська"]},
    "19": {"code": "19", "name": "Тернопільська область", "alt_names": ["Тернопільська"]},
    "20": {"code": "20", "name": "Харківська область", "alt_names": ["Харківська"]},
    "21": {"code": "21", "name": "Херсонська область", "alt_names": ["Херсонська"]},
    "22": {"code": "22", "name": "Хмельницька область", "alt_names": ["Хмельницька"]},
    "23": {"code": "23", "name": "Черкаська область", "alt_names": ["Черкаська"]},
    "24": {"code": "24", "name": "Чернівецька область", "alt_names": ["Чернівецька"]},
    "25": {"code": "25", "name": "Чернігівська область", "alt_names": ["Чернігівська"]},
    "26": {"code": "26", "name": "м. Київ", "alt_names": ["Київ"]},
    "27": {"code": "27", "name": "м. Севастополь", "alt_names": ["Севастополь"]},
}


def normalize_region(name_or_code):
    if name_or_code is None:
        return "00", "Unknown"

    value = str(name_or_code).strip().lower()

    if value[:2].isdigit():
        code = value[:2]
        if code in UKRAINE_REGIONS:
            return UKRAINE_REGIONS[code]["code"], UKRAINE_REGIONS[code]["name"]

    for code, data in UKRAINE_REGIONS.items():
        if value == data["name"].lower() or value in [a.lower() for a in data["alt_names"]]:
            return data["code"], data["name"]

    return "00", str(name_or_code)

def normalize_region_pop(name_or_code):
    if not name_or_code:
        return None, None

    value = str(name_or_code).strip().lower()

    if value[:2].isdigit():
        region = UKRAINE_REGIONS.get(value[:2])
        if region:
            return region["code"], region["name"]

    for code, data in UKRAINE_REGIONS.items():
        if value == data["name"].lower() or value in data["alt_names"]:
            return data["code"], data["name"]

    return None, None