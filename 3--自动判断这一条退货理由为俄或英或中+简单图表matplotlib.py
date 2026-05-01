import csv
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Dict

LOW_RISK_THRESHOLD = 40
HIGH_RISK_THRESHOLD = 70

ELECTRONICS_CATEGORIES = {
    "electronics", "smartphone", "laptop", "phone",
    "телефон", "электроника",
    "цифровая и бытовая техника",
}

CLOTHING_CATEGORIES = {
    "clothes", "clothing", "apparel",
    "одежда", "одежда и обувь",
}

FURNITURE_CATEGORIES = {
    "мебель", "мебель и товары для дома",
}

FOOD_CATEGORIES = {
    "продукты", "продукты питания",
}

BEAUTY_CATEGORIES = {
    "красота и здоровье",
}

DIGITAL_PRODUCTS_CATEGORIES = {
    "цифровые продукты",
}

AUTO_PARTS_CATEGORIES = {
    "автозапчасти и аксессуары",
}

CHILDREN_CATEGORIES = {
    "товары для детей",
}

TOOLS_GARDEN_CATEGORIES = {
    "инструменты и садовая техника",
}

SPORTS_CATEGORIES = {
    "спорттовары",
}

@dataclass
class ReturnRequest:
    request_id: str
    buyer_id: str
    return_reason: str
    product_value: float
    return_history: int
    days_since_delivery: int
    has_photo_evidence: bool
    logistics_status: str
    product_category: str

@dataclass
class DecisionResult:
    request_id: str
    risk_score: int
    decision: str
    explanation: str

def parse_bool(value: str) -> bool:
    return value.strip().lower() in ("1", "true", "yes", "y", "t")

def load_requests_from_csv(path: str) -> List[ReturnRequest]:
    requests: List[ReturnRequest] = []
    with open(path, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                req = ReturnRequest(
                    request_id=row["request_id"],
                    buyer_id=row["buyer_id"],
                    return_reason=row["return_reason"],
                    product_value=float(row["product_value"]),
                    return_history=int(row["return_history"]),
                    days_since_delivery=int(row["days_since_delivery"]),
                    has_photo_evidence=parse_bool(row["has_photo_evidence"]),
                    logistics_status=row["logistics_status"].strip().lower(),
                    product_category=row["product_category"],
                )
                requests.append(req)
            except Exception:
                pass
    return requests

def get_buyer_risk_level(return_history: int) -> str:
    if return_history >= 4:
        return "HIGH"
    elif return_history >= 2:
        return "MEDIUM"
    else:
        return "LOW"

def detect_language(text: str) -> str:
    has_cyrillic = False
    has_cjk = False
    for ch in text:
        code = ord(ch)
        if 0x0400 <= code <= 0x04FF:
            has_cyrillic = True
        if 0x4E00 <= code <= 0x9FFF:
            has_cjk = True
    if has_cjk:
        return "zh"
    if has_cyrillic:
        return "ru"
    return "en"

def calculate_risk_score(req: ReturnRequest) -> int:
    score = 0
    raw_reason = req.return_reason or ""
    reason = raw_reason.lower()
    category = req.product_category.lower()

    quality_keywords = [
        "брак", "дефект", "слом", "неисправ", "полом", "поврежд",
        "defect", "broken", "damage", "damaged", "not working", "malfunction",
        "质量", "瑕疵", "坏了"
    ]
    size_keywords = [
        "размер", "мал", "вел", "не подош", "не подходит", "маломер", "большемер",
        "size", "fit", "too big", "too small", "doesn't fit",
        "尺寸", "不合适", "偏大", "偏小"
    ]
    subjective_keywords = [
        "не нравится", "передумал", "передумала", "не нужен", "не нужна",
        "цвет не нравится", "не тот цвет",
        "don’t like", "don't like", "no longer needed",
        "changed mind", "change mind", "wrong color",
        "不想要", "不喜欢", "颜色不喜欢"
    ]

    reason_type = "other"
    if any(k in reason for k in quality_keywords):
        score += 20
        reason_type = "quality"
    elif any(k in reason for k in size_keywords):
        score += 10
        reason_type = "size"
    elif any(k in reason for k in subjective_keywords):
        score += 30
        reason_type = "subjective"
    else:
        score += 25

    if req.product_value > 5000:
        score += 25
    elif req.product_value > 1000:
        score += 15
    elif req.product_value > 300:
        score += 5

    buyer_risk = get_buyer_risk_level(req.return_history)
    if buyer_risk == "HIGH":
        score += 30
    elif buyer_risk == "MEDIUM":
        score += 15
    else:
        score += 5

    if req.days_since_delivery <= 3:
        score += 0
    elif req.days_since_delivery <= 14:
        score += 5
    else:
        score += 15

    if not req.has_photo_evidence:
        score += 10

    if req.logistics_status in ("lost", "damaged"):
        score -= 15
    elif req.logistics_status == "delayed":
        score -= 5

    if category in ELECTRONICS_CATEGORIES:
        if reason_type == "quality":
            score += 10
        elif reason_type == "subjective":
            score += 5

    if category in CLOTHING_CATEGORIES:
        if reason_type == "size":
            score -= 5

    if category in FURNITURE_CATEGORIES:
        if reason_type == "quality":
            score += 8
        elif req.logistics_status in ("damaged", "lost"):
            score += 10

    if category in FOOD_CATEGORIES:
        if reason_type == "quality":
            score += 12

    if category in BEAUTY_CATEGORIES:
        if reason_type == "quality":
            score += 10
        elif "аллерг" in reason:
            score += 5


    if category in DIGITAL_PRODUCTS_CATEGORIES:
        if reason_type == "subjective":
            score -= 5
        if reason_type == "quality":
            score += 5

    if category in AUTO_PARTS_CATEGORIES:
        if reason_type in ("quality", "size"):
            score += 10

    if category in CHILDREN_CATEGORIES:
        if reason_type == "quality":
            score += 12

    if category in TOOLS_GARDEN_CATEGORIES:
        if reason_type == "quality":
            score += 5

    if category in SPORTS_CATEGORIES:
        if reason_type == "size":
            score -= 3

    return max(int(score), 0)

def decide_action(risk_score: int) -> str:
    if risk_score < LOW_RISK_THRESHOLD:
        return "AUTO_APPROVE"
    elif risk_score <= HIGH_RISK_THRESHOLD:
        return "OFFER_ALTERNATIVE"
    else:
        return "NEED_MANUAL_REVIEW"

def build_explanation(req: ReturnRequest, risk_score: int, decision: str) -> str:
    buyer_risk = get_buyer_risk_level(req.return_history)
    detected_lang = detect_language(req.return_reason or "")
    parts = [
        f"Base reason: {req.return_reason}",
        f"Detected language: {detected_lang}",
        f"Product value: {req.product_value:.2f}",
        f"Buyer return history (30 days): {req.return_history}",
        f"Buyer risk level: {buyer_risk}",
        f"Days since delivery: {req.days_since_delivery}",
        f"Has photo evidence: {req.has_photo_evidence}",
        f"Logistics status: {req.logistics_status}",
        f"Category: {req.product_category}",
        f"Computed risk score: {risk_score}",
    ]
    if decision == "AUTO_APPROVE":
        parts.append("Decision: AUTO_APPROVE – low risk.")
    elif decision == "OFFER_ALTERNATIVE":
        parts.append("Decision: OFFER_ALTERNATIVE – medium risk.")
    else:
        parts.append("Decision: NEED_MANUAL_REVIEW – high risk.")
    return " | ".join(parts)

def process_requests(requests: List[ReturnRequest]) -> List[DecisionResult]:
    results: List[DecisionResult] = []
    for req in requests:
        risk = calculate_risk_score(req)
        decision = decide_action(risk)
        explanation = build_explanation(req, risk, decision)
        results.append(
            DecisionResult(
                request_id=req.request_id,
                risk_score=risk,
                decision=decision,
                explanation=explanation,
            )
        )
    return results

def summarize_results(results: List[DecisionResult]) -> Dict[str, int]:
    summary = {
        "AUTO_APPROVE": 0,
        "OFFER_ALTERNATIVE": 0,
        "NEED_MANUAL_REVIEW": 0,
    }
    for r in results:
        summary[r.decision] += 1
    return summary

def plot_decision_summary(summary: Dict[str, int]) -> None:
    labels = list(summary.keys())
    values = [summary[k] for k in labels]

    plt.figure()
    plt.bar(labels, values)
    plt.title("Decision distribution")
    plt.xlabel("Decision type")
    plt.ylabel("Count")
    plt.tight_layout()

    output_path = "decision_summary.png"
    plt.savefig(output_path)
    plt.close()

def main():
    csv_path = "russian_returns_500_full_10_categories.csv"
    print(f"Loading data from: {csv_path}")
    requests = load_requests_from_csv(csv_path)
    print(f"Loaded {len(requests)} return requests.")

    results = process_requests(requests)
    summary = summarize_results(results)

    print("\n=== Summary of decisions ===")
    for decision, count in summary.items():
        print(f"{decision}: {count}")

    plot_decision_summary(summary)

    print("\n=== Sample explanations (first 5) ===")
    for r in results[:5]:
        print(f"\nRequest ID: {r.request_id}")
        print(r.explanation)

    output_path = "refund_decisions.csv"
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["request_id", "risk_score", "decision", "explanation"])
        writer.writeheader()
        for r in results:
            writer.writerow({
                "request_id": r.request_id,
                "risk_score": r.risk_score,
                "decision": r.decision,
                "explanation": r.explanation,
            })

    print(f"\nDecision results saved to: {output_path}")

if __name__ == "__main__":
    main()
