QUIZ_QUESTIONS = [
    {
        "name": "commission",
        "question": (
            "Сумма покупки — 1 000 ₽, комиссия — 0,2 %. "
            "Сколько составит комиссия?"
        ),
        "options": [("a", "0,2 ₽"), ("b", "2 ₽"), ("c", "20 ₽")],
        "answer": "b",
        "explanation": "1 000 × 0,002 = 2 ₽.",
    },
    {
        "name": "cash",
        "question": "Цена криптовалюты в портфеле упала на 10 %. Что произойдёт со свободными рублями?",
        "options": [
            ("a", "Их сумма не изменится"),
            ("b", "Они тоже уменьшатся на 10 %"),
            ("c", "Они автоматически уйдут на покупку"),
        ],
        "answer": "a",
        "explanation": "Свободные рубли не зависят от цены монет. Меняется только стоимость криптовалюты.",
    },
    {
        "name": "diversification",
        "question": "Зачем добавлять в учебный портфель второй актив?",
        "options": [
            ("a", "Чтобы гарантировать прибыль"),
            ("b", "Чтобы вообще не платить комиссию"),
            ("c", "Чтобы результат меньше зависел от одной монеты"),
        ],
        "answer": "c",
        "explanation": "Распределение снижает зависимость от одного актива, но не гарантирует прибыль.",
    },
]


def learning_progress(trades):
    ordered = sorted(trades, key=lambda trade: trade["id"])
    buys = [trade for trade in ordered if trade["side"] == "buy"]
    sells = [trade for trade in ordered if trade["side"] == "sell"]
    holdings = {}
    for trade in ordered:
        symbol = trade["symbol"]
        if trade["side"] == "buy":
            change = trade["quantity"]
        else:
            change = -trade["quantity"]
        holdings[symbol] = holdings.get(symbol, 0) + change
    held_symbols = {
        symbol for symbol, quantity in holdings.items()
        if quantity >= 0.00000001
    }
    steps = [
        {"number": 1, "title": "Первая покупка", "done": bool(buys)},
        {"number": 2, "title": "Продажа части актива", "done": bool(sells)},
        {
            "number": 3,
            "title": "Второй актив в портфеле",
            "done": bool(sells) and len(held_symbols) >= 2,
        },
    ]
    completed = sum(step["done"] for step in steps)
    current_step = 4
    for step in steps:
        if not step["done"]:
            current_step = step["number"]
            break
    first_symbol = buys[0]["symbol"] if buys else None
    return {
        "steps": steps,
        "completed": completed,
        "current_step": current_step,
        "progress_percent": round(completed / 3 * 100),
        "first_buy": buys[0] if buys else None,
        "last_sell": sells[-1] if sells else None,
        "next_symbol": "ETH" if first_symbol != "ETH" else "BTC",
    }


def check_answers(form):
    results = {}
    score = 0

    for question in QUIZ_QUESTIONS:
        selected = form.get(question["name"], "")
        is_correct = selected == question["answer"]
        if is_correct:
            score += 1
        correct_text = ""
        for value, text in question["options"]:
            if value == question["answer"]:
                correct_text = text
                break
        results[question["name"]] = {
            "selected": selected,
            "is_correct": is_correct,
            "correct_text": correct_text,
            "explanation": question["explanation"],
        }

    return {"score": score, "total": len(QUIZ_QUESTIONS), "results": results}
