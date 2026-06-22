from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from typing import Dict, List
import uvicorn


# ==================== ФИЛЬТР ДЛЯ ФОРМАТИРОВАНИЯ ДЕНЕГ ====================
def format_money(value):
    """Форматирует сумму в миллионах рублей"""
    if value is None:
        return "0"
    millions = value / 1_000_000
    if millions >= 1:
        return f"{millions:.2f} млн руб."
    else:
        thousands = value / 1_000
        return f"{thousands:.0f} тыс. руб."


# ==================== СОЗДАНИЕ ПРИЛОЖЕНИЯ ====================
app = FastAPI(title="GrantFinder")
templates = Jinja2Templates(directory="templates")

# Регистрируем фильтр для использования в шаблонах
templates.env.filters['format_money'] = format_money


# ==================== ГОТОВЫЕ ДАННЫЕ ====================

FUNDS = {
    1: {"name": "РНФ", "keywords": "научные исследования фундаментальные публикации"},
    2: {"name": "ФСИ", "keywords": "инновации стартапы коммерциализация НИОКР"},
    3: {"name": "Минобрнауки", "keywords": "государственные программы образование наука"},
    4: {"name": "Фонд Потанина", "keywords": "образование стипендии молодёжь социальные проекты"},
    5: {"name": "РФРИТ", "keywords": "IT информационные технологии разработка ПО цифровизация"},
}

WEIGHTS = {
    "science": {
        "publications": 0.35,
        "novelty": 0.35,
        "partnership": 0.15,
        "reporting": 0.15,
        "commercialization": 0.10,
    },
    "implementation": {
        "commercialization": 0.35,
        "partnership": 0.25,
        "novelty": 0.15,
        "reporting": 0.15,
        "publications": 0.10,
    }
}

LOCAL_PRIORITIES = {
    1: {"publications": 0.336, "novelty": 0.296, "partnership": 0.100, "reporting": 0.233, "commercialization": 0.042},
    2: {"publications": 0.112, "novelty": 0.197, "partnership": 0.200, "reporting": 0.200, "commercialization": 0.336},
    3: {"publications": 0.253, "novelty": 0.244, "partnership": 0.300, "reporting": 0.100, "commercialization": 0.160},
    4: {"publications": 0.224, "novelty": 0.164, "partnership": 0.134, "reporting": 0.300, "commercialization": 0.084},
    5: {"publications": 0.075, "novelty": 0.099, "partnership": 0.266, "reporting": 0.167, "commercialization": 0.378},
}

# ИСПРАВЛЕНО! РНФ и РФРИТ поменяны местами для IT
COSINE_SIMILARITY = {
    "it": {1: 0.38, 2: 0.65, 3: 0.42, 4: 0.15, 5: 0.88},
    "ecology": {1: 0.75, 2: 0.41, 3: 0.58, 4: 0.22, 5: 0.08},
    "chemistry": {1: 0.85, 2: 0.45, 3: 0.68, 4: 0.10, 5: 0.05},
    "energy": {1: 0.82, 2: 0.50, 3: 0.62, 4: 0.18, 5: 0.12},
}

CONTESTS = [
    {"fund_id": 1, "title": "Конкурс малых отдельных научных групп", "min_funding": 1000000, "max_funding": 1500000, "deadline": "2026-09-16", "link": "https://rscf.ru/contests/"},
    {"fund_id": 1, "title": "Региональный конкурс малых отдельных научных групп", "min_funding": 1000000, "max_funding": 1500000, "deadline": "2026-09-15", "link": "https://rscf.ru/contests/"},
    {"fund_id": 1, "title": "Региональный конкурс отдельных научных групп", "min_funding": 2000000, "max_funding": 3500000, "deadline": "2026-09-15", "link": "https://rscf.ru/contests/"},
    {"fund_id": 1, "title": "Конкурс отдельных научных групп", "min_funding": 4000000, "max_funding": 7000000, "deadline": "2026-10-15", "link": "https://rscf.ru/contests/"},
    {"fund_id": 2, "title": "РАЗВИТИЕ-ПРОМ", "min_funding": 1000000, "max_funding": 30000000, "deadline": "2026-07-13", "link": "https://fasie.ru/press/fund/razvitie-prom-2/"},
    {"fund_id": 2, "title": "РАЗВИТИЕ-ИИ", "min_funding": 1000000, "max_funding": 300000000, "deadline": "2026-07-20", "link": "https://fasie.ru/press/fund/razvitie-ai-3/"},
    {"fund_id": 2, "title": "РАЗВИТИЕ-БИО", "min_funding": 1000000, "max_funding": 300000000, "deadline": "2026-07-13", "link": "https://fasie.ru/press/fund/razvitie-bio/"},
    {"fund_id": 3, "title": "Гранты на разработку научных приборов", "min_funding": 1000000, "max_funding": 1000000, "deadline": "2026-04-13", "link": "https://minobrnauki.gov.ru/grants/grants/?ELEMENT_ID=99920"},
    {"fund_id": 3, "title": "Четвертый конкурс грантов для популяризаторов науки", "min_funding": 1000000, "max_funding": 1000000, "deadline": "2026-03-20", "link": "https://minobrnauki.gov.ru/grants/grants/?ELEMENT_ID=99872"},
    {"fund_id": 4, "title": "Конкурс событий для сообщества #Мынасвязи", "min_funding": 100000, "max_funding": 25000000, "deadline": "2026-11-30", "link": "https://fondpotanin.ru/competitions/konkurs-sobytiy-dlya-soobshchestva-mynasvyazi/"},
    {"fund_id": 4, "title": "Профессиональное развитие", "min_funding": 50000, "max_funding": 300000, "deadline": "2026-09-01", "link": "https://fondpotanin.ru/competitions/konkurs-professionalnogo-razvitiya/"},
    {"fund_id": 5, "title": "Гранты на внедрение российских IT-решений", "min_funding": 100000000, "max_funding": 2000000000, "deadline": "2026-12-31", "link": "https://rfrit.ru/support-measure/grants/grant-na-vnedrenie-rossiiskii-it-reshenii/"},
]


# ==================== ЛОГИКА РАСЧЁТА ====================

def calculate_rating(scenario: str, direction: str) -> List[Dict]:
    """
    Расчёт рейтинга фондов с использованием готовых таблиц
    """
    weights = WEIGHTS[scenario]
    results = []

    for fund_id, fund_info in FUNDS.items():
        # 1. Базовый рейтинг (SAW): BSᵢ = Σ Wₖ × Vₖ
        bs = 0
        priorities = LOCAL_PRIORITIES[fund_id]
        for criterion, weight in weights.items():
            bs += weight * priorities.get(criterion, 0)

        # 2. Косинусное сходство (из готовой таблицы)
        cos_theta = COSINE_SIMILARITY[direction][fund_id]

        # 3. Аддитивная свёртка: Sᵢ = 0.6 × BSᵢ + 0.4 × cos(θᵢ)
        score = 0.6 * bs + 0.4 * cos_theta

        results.append({
            "fund_id": fund_id,
            "name": fund_info["name"],
            "score": round(score, 4),
            "cosine": cos_theta,
            "bs": round(bs, 4),
        })

    # Сортировка по убыванию
    results.sort(key=lambda x: x["score"], reverse=True)

    # Нормализация в проценты (относительно лучшего)
    max_score = results[0]["score"]
    for idx, r in enumerate(results):
        r["percentage"] = round((r["score"] / max_score) * 100)
        r["rank"] = idx + 1

    return results


def get_contests(fund_id: int) -> List[Dict]:
    """Получить конкурсы для фонда"""
    return [c for c in CONTESTS if c["fund_id"] == fund_id]


# ==================== МАРШРУТЫ ====================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Главная страница с формой выбора параметров"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/result", response_class=HTMLResponse)
async def calculate_result(
        request: Request,
        scenario: str = Form(...),
        direction: str = Form(...)
):
    """Расчёт и отображение рейтинга"""
    results = calculate_rating(scenario, direction)

    scenario_name = "Наука" if scenario == "science" else "Внедрение"
    direction_names = {
        "it": "IT",
        "ecology": "Экология",
        "chemistry": "Химия / Материалы",
        "energy": "Энергетика"
    }

    return templates.TemplateResponse("results.html", {
        "request": request,
        "results": results,
        "scenario": scenario_name,
        "direction": direction_names[direction],
    })


@app.get("/fund/{fund_id}", response_class=HTMLResponse)
async def get_fund_details(request: Request, fund_id: int):
    """Детали фонда и его конкурсы"""
    fund_name = FUNDS[fund_id]["name"]
    contests = get_contests(fund_id)

    return templates.TemplateResponse("fund.html", {
        "request": request,
        "fund_name": fund_name,
        "grants": contests,
    })


# ==================== ЗАПУСК ====================

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)