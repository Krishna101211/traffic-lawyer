from typing import List, Dict, Optional
from .utils import logger, Timer


EVAL_QUESTIONS = [
    {
        "question": "What is the fine for driving without a helmet?",
        "question_type": "fine_penalty",
        "expected_keywords": ["1000", "helmet", "suspension"],
    },
    {
        "question": "What should I do if I meet with an accident?",
        "question_type": "accident_emergency",
        "expected_keywords": ["fir", "police", "hospital", "insurance"],
    },
    {
        "question": "Traffic police officer is asking for bribe, what should I do?",
        "question_type": "police_misconduct",
        "expected_keywords": ["bribe", "complaint", "1064", "e-challan"],
    },
    {
        "question": "What are my rights when stopped by traffic police?",
        "question_type": "rights_complaint",
        "expected_keywords": ["rights", "section", "challan", "receipt"],
    },
    {
        "question": "How to get a driving license in Maharashtra?",
        "question_type": "license_registration",
        "expected_keywords": ["license", "rto", "test", "documents"],
    },
    {
        "question": "What is the penalty for drunk driving?",
        "question_type": "fine_penalty",
        "expected_keywords": ["10000", "imprisonment", "6 month"],
    },
    {
        "question": "How to challenge a wrong e-challan?",
        "question_type": "rights_complaint",
        "expected_keywords": ["challan", "parivahan", "challenge", "evidence"],
    },
    {
        "question": "Other car hit me and ran away, what should I do?",
        "question_type": "accident_emergency",
        "expected_keywords": ["hit and run", "fir", "witness", "number"],
    },
]


def _check_keywords(answer: str, keywords: List[str]) -> Dict[str, bool]:
    answer_lower = answer.lower()
    return {kw: kw.lower() in answer_lower for kw in keywords}


def _calculate_relevance(answer: str, keywords: List[str]) -> float:
    if not keywords:
        return 1.0
    checks = _check_keywords(answer, keywords)
    found = sum(1 for v in checks.values() if v)
    return found / len(keywords)


def _check_no_hallucination(answer: str) -> bool:
    answer_lower = answer.lower()
    hallucination_signals = [
        "i'm not sure",
        "i don't have information",
        "i cannot find",
        "as an ai",
    ]
    return not any(signal in answer_lower for signal in hallucination_signals)


def _check_citation_present(answer: str) -> bool:
    return "[" in answer and "]" in answer


def evaluate_single(
    question: str,
    answer: str,
    question_type: str = "",
    expected_keywords: Optional[List[str]] = None,
) -> Dict:
    result = {
        "question": question,
        "question_type": question_type,
        "answer_length": len(answer),
        "has_citation": _check_citation_present(answer),
        "no_hallucination": _check_no_hallucination(answer),
    }

    if expected_keywords:
        keyword_checks = _check_keywords(answer, expected_keywords)
        relevance = _calculate_relevance(answer, expected_keywords)
        result["keyword_checks"] = keyword_checks
        result["relevance_score"] = round(relevance, 2)
        result["keywords_found"] = sum(1 for v in keyword_checks.values() if v)
        result["keywords_total"] = len(expected_keywords)

    score = 0.0
    max_score = 0.0

    if "relevance_score" in result:
        score += result["relevance_score"] * 40
        max_score += 40

    if result["has_citation"]:
        score += 20
    max_score += 20

    if result["no_hallucination"]:
        score += 20
    max_score += 20

    if result["answer_length"] > 50:
        score += 20
    max_score += 20

    result["score"] = round(score, 1)
    result["max_score"] = max_score
    result["percentage"] = round((score / max_score) * 100, 1) if max_score > 0 else 0

    return result


def run_evaluation(session_id: str = "eval") -> Dict:
    from .agent import get_answer

    logger.info(f"Starting evaluation with {len(EVAL_QUESTIONS)} questions")
    results = []

    with Timer("full_evaluation"):
        for i, q in enumerate(EVAL_QUESTIONS):
            logger.info(f"Evaluating question {i + 1}/{len(EVAL_QUESTIONS)}")
            try:
                answer, token_usage = get_answer(q["question"], session_id=session_id)
                result = evaluate_single(
                    question=q["question"],
                    answer=answer,
                    question_type=q["question_type"],
                    expected_keywords=q["expected_keywords"],
                )
                result["tokens_used"] = token_usage["total_tokens"]
                result["error"] = None
            except Exception as e:
                result = {
                    "question": q["question"],
                    "error": str(e),
                    "score": 0,
                    "percentage": 0,
                }
                logger.error(f"Evaluation failed for Q{i + 1}: {e}")

            results.append(result)

    total_score = sum(r["percentage"] for r in results if "percentage" in r)
    avg_score = total_score / len(results) if results else 0
    errors = sum(1 for r in results if r.get("error"))

    summary = {
        "total_questions": len(EVAL_QUESTIONS),
        "average_score": round(avg_score, 1),
        "errors": errors,
        "results": results,
    }

    logger.info(
        f"Evaluation complete: avg={avg_score:.1f}%, errors={errors}",
    )

    return summary


def print_evaluation_report(summary: Dict):
    print("\n" + "=" * 60)
    print("RAG EVALUATION REPORT")
    print("=" * 60)
    print(f"Total Questions: {summary['total_questions']}")
    print(f"Average Score:   {summary['average_score']}%")
    print(f"Errors:          {summary['errors']}")
    print("-" * 60)

    for i, r in enumerate(summary["results"]):
        status = "ERROR" if r.get("error") else f"{r.get('percentage', 0)}%"
        print(f"\nQ{i + 1}: {r['question'][:60]}...")
        print(f"    Score: {status}")
        if r.get("error"):
            print(f"    Error: {r['error']}")
        elif "keyword_checks" in r:
            found = r.get("keywords_found", 0)
            total = r.get("keywords_total", 0)
            print(f"    Keywords: {found}/{total}")
            print(f"    Citation: {'Yes' if r.get('has_citation') else 'No'}")
            print(f"    Tokens:   {r.get('tokens_used', 0)}")

    print("\n" + "=" * 60)


if __name__ == "__main__":
    summary = run_evaluation()
    print_evaluation_report(summary)
