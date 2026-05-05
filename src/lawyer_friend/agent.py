import asyncio
import re
import time
from typing import List, TypedDict, Literal, Optional
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.documents import Document
from langchain_core.callbacks import BaseCallbackHandler

from langgraph.graph import END, StateGraph

from .config import config
from .utils import (
    logger,
    validate_input,
    sanitize_input,
    extract_retry_delay,
    is_quota_exhausted,
    Timer,
)
from .memory import get_session, save_session
from .cache import cache
from .retriever import hybrid_search
from .prompts import get_prompt

load_dotenv()

QUOTA_EXHAUSTED_MSG = (
    "I'm sorry, the API quota has been exhausted. "
    "Please try again later or check your Groq plan at https://console.groq.com"
)

GREETING_PATTERNS = re.compile(
    r"^(hi|hello|hey|howdy|greetings|good\s*(morning|afternoon|evening|night)|"
    r"what'?s\s*up|sup|yo|hola|namaste|namaskar)\b",
    re.IGNORECASE,
)

IDENTITY_PATTERNS = re.compile(
    r"(who\s+are\s+you|what\s+are\s+you|what'?s\s+your\s+name|"
    r"tell\s+me\s+about\s+yourself|introduce\s+yourself|"
    r"what\s+can\s+you\s+do|what\s+do\s+you\s+do|"
    r"are\s+you\s+a\s+(bot|ai|robot|assistant|lawyer|attorney))",
    re.IGNORECASE,
)

THANK_PATTERNS = re.compile(
    r"^(thanks|thank\s+you|thx|ty|appreciate\s+it|thanks\s+a\s+lot|"
    r"thank\s+you\s+so\s+much|many\s+thanks)\b",
    re.IGNORECASE,
)

BYE_PATTERNS = re.compile(
    r"^(bye|goodbye|see\s+you|later|take\s*care|good\s*night|"
    r"have\s*a\s*good\s*day|cheers|cya|ttyl)\b",
    re.IGNORECASE,
)


class TokenTracker(BaseCallbackHandler):
    def __init__(self):
        self.prompt_tokens = 0
        self.completion_tokens = 0
        self.total_tokens = 0

    def on_llm_end(self, response, **kwargs):
        try:
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                self.prompt_tokens += response.usage_metadata.get("input_tokens", 0)
                self.completion_tokens += response.usage_metadata.get(
                    "output_tokens", 0
                )
                self.total_tokens += response.usage_metadata.get("total_tokens", 0)
            elif hasattr(response, "llm_output") and response.llm_output:
                usage = response.llm_output.get("token_usage", {})
                self.prompt_tokens += usage.get("prompt_tokens", 0)
                self.completion_tokens += usage.get("completion_tokens", 0)
                self.total_tokens += usage.get("total_tokens", 0)
        except (AttributeError, TypeError):
            pass


def _create_llm(
    token_tracker: Optional[TokenTracker] = None,
    temperature: float = 0.0,
    model_name: Optional[str] = None,
) -> ChatGroq:
    if model_name is None:
        model_name = config.llm.primary_model
    return ChatGroq(
        model=model_name,
        temperature=temperature,
        max_retries=config.llm.max_retries,
        timeout=config.llm.timeout,
        callbacks=[token_tracker] if token_tracker else None,
    )


async def _ainvoke_with_fallback(
    prompt: ChatPromptTemplate,
    variables: dict,
    token_tracker: Optional[TokenTracker] = None,
    max_retries: int = 3,
) -> str:
    models = [config.llm.primary_model] + config.llm.fallback_models
    last_error: Exception | None = None

    for model_name in models:
        for attempt in range(max_retries):
            try:
                llm = _create_llm(token_tracker, model_name=model_name)
                chain = prompt | llm | StrOutputParser()
                result = await chain.ainvoke(variables)
                if model_name != config.llm.primary_model:
                    logger.warning(
                        "Used fallback model",
                        extra={"model": model_name, "attempt": attempt + 1},
                    )
                return result
            except Exception as e:
                last_error = e
                if is_quota_exhausted(e) and model_name == models[-1]:
                    raise
                delay = extract_retry_delay(e) * (1.5**attempt)
                delay = min(delay, 120)
                logger.warning(
                    f"Retry {attempt + 1}/{max_retries} for {model_name}",
                    extra={"delay": delay, "error": str(e)[:100]},
                )
                await asyncio.sleep(delay)
        logger.warning(f"Model {model_name} exhausted retries, trying next")

    raise last_error  # type: ignore[misc]


def _invoke_with_fallback(
    prompt: ChatPromptTemplate,
    variables: dict,
    token_tracker: Optional[TokenTracker] = None,
    max_retries: int = 3,
) -> str:
    models = [config.llm.primary_model] + config.llm.fallback_models
    last_error: Exception | None = None

    for model_name in models:
        for attempt in range(max_retries):
            try:
                llm = _create_llm(token_tracker, model_name=model_name)
                chain = prompt | llm | StrOutputParser()
                result = chain.invoke(variables)
                if model_name != config.llm.primary_model:
                    logger.warning(
                        "Used fallback model",
                        extra={"model": model_name, "attempt": attempt + 1},
                    )
                return result
            except Exception as e:
                last_error = e
                if is_quota_exhausted(e) and model_name == models[-1]:
                    raise
                delay = extract_retry_delay(e) * (1.5**attempt)
                delay = min(delay, 120)
                logger.warning(
                    f"Retry {attempt + 1}/{max_retries} for {model_name}",
                    extra={"delay": delay, "error": str(e)[:100]},
                )
                time.sleep(delay)
        logger.warning(f"Model {model_name} exhausted retries, trying next")

    raise last_error  # type: ignore[misc]


class GraphState(TypedDict):
    question: str
    original_question: str
    question_type: str
    generation: str
    documents: List[Document]
    retry_count: int
    is_greeting: bool
    greeting_response: str
    doc_grade: str
    session_id: str
    conversation_context: str
    user_language: str
    user_type: str
    citations: List[dict]
    sub_questions: List[str]
    answer_grade: str


def _handle_greeting(question: str) -> tuple:
    q = question.strip()

    if GREETING_PATTERNS.match(q):
        import random

        responses = [
            "Hello! I'm **Lawyer Friend**, your personal legal assistant for Maharashtra traffic rules. How can I help you today?",
            "Hi there! Lawyer Friend here. Ask me anything about traffic rules, fines, licenses, or accident procedures!",
            "Hey! Welcome! I'm Lawyer Friend, your go-to assistant for all Maharashtra traffic and motor vehicle law questions. What would you like to know?",
            "Namaste! Lawyer Friend at your service. Whether it's about fines, rules, or emergency procedures, I'm here to help!",
        ]
        return True, random.choice(responses)

    if IDENTITY_PATTERNS.search(q):
        return True, (
            "I'm **Lawyer Friend** - your friendly legal assistant specializing in **Maharashtra Traffic Rules and Motor Vehicle Laws**.\n\n"
            "Here's what I can help you with:\n"
            "- **Traffic Rules** - Understand any traffic rule or regulation\n"
            "- **Fines & Penalties** - Know exact penalties for violations\n"
            "- **Accident Procedures** - Step-by-step emergency guidance\n"
            "- **Violation Check** - Describe your situation, get legal analysis\n"
            "- **License & Registration** - DL, RC, permits, and documentation\n"
            "- **Your Rights** - Know your rights during traffic stops\n"
            "- **Police Misconduct** - What to do if an officer misbehaves or overcharges\n"
            "- **File Complaints** - How to complain against wrongful action\n\n"
            "Just ask me anything and I'll find the answer for you!"
        )

    if THANK_PATTERNS.match(q):
        import random

        responses = [
            "You're welcome! Feel free to ask if you have any more questions about traffic rules.",
            "Happy to help! Don't hesitate to ask anything else.",
            "Glad I could help! Remember, I'm here whenever you need legal guidance on traffic matters.",
        ]
        return True, random.choice(responses)

    if BYE_PATTERNS.match(q):
        import random

        responses = [
            "Goodbye! Drive safe and follow the rules. Lawyer Friend is always here when you need me!",
            "Take care! Remember - safety first. See you next time!",
            "Bye! Have a safe journey. Come back anytime you need help with traffic rules!",
        ]
        return True, random.choice(responses)

    return False, ""


def _format_docs(docs: List[Document]) -> str:
    formatted = []
    for i, doc in enumerate(docs):
        source = doc.metadata.get("source", "Unknown")
        page = doc.metadata.get("page", "Unknown")
        section = doc.metadata.get("section", "")
        rule = doc.metadata.get("rule", "")
        ref = f"[Doc {i + 1}]"
        if section:
            ref += f" (Section {section}"
            if rule:
                ref += f", Rule {rule}"
            ref += ")"
        ref += f" (Source: {source}, Page: {page})"
        formatted.append(f"{ref}\n{doc.page_content}")
    return "\n\n".join(formatted)


def _extract_citations(docs: List[Document]) -> List[dict]:
    citations = []
    for i, doc in enumerate(docs):
        source = doc.metadata.get("source", "Unknown")
        page = doc.metadata.get("page", "Unknown")
        section = doc.metadata.get("section", "")
        rule = doc.metadata.get("rule", "")
        rerank_score = doc.metadata.get("rerank_score", "")
        citations.append(
            {
                "index": i + 1,
                "source": source,
                "page": page,
                "section": section,
                "rule": rule,
                "rerank_score": rerank_score,
            }
        )
    return citations


def _build_conversation_block(session_id: str) -> str:
    session = get_session(session_id)
    context = session.get_context_string()
    if not context:
        return ""
    return f"Previous conversation:\n{context}\n\nConsider this context when answering the current question."


def _get_user_context(session_id: str) -> tuple:
    session = get_session(session_id)
    return session.profile.language, session.profile.user_type


def check_greeting(state):
    logger.debug("Node: check_greeting")
    question = state["question"]
    is_greeting, response = _handle_greeting(question)
    return {
        "question": question,
        "original_question": question,
        "is_greeting": is_greeting,
        "greeting_response": response,
    }


def classify_question(state):
    logger.debug("Node: classify_question")
    question = state["question"]
    session_id = state.get("session_id", "")
    token_tracker = state.get("_token_tracker")

    conversation_context = _build_conversation_block(session_id)
    prompt_text = get_prompt("classify")

    prompt = ChatPromptTemplate.from_template(prompt_text)
    question_type = (
        _invoke_with_fallback(
            prompt,
            {"question": question, "conversation_context": conversation_context},
            token_tracker,
        )
        .strip()
        .lower()
    )

    valid_types = config.valid_question_types
    if question_type not in valid_types:
        question_type = "general"

    logger.info(f"Classified as: {question_type}", extra={"question": question[:80]})
    return {
        "question": question,
        "question_type": question_type,
        "retry_count": 0,
        "conversation_context": conversation_context,
    }


def decompose_query(state):
    logger.debug("Node: decompose_query")
    question = state["question"]
    question_type = state["question_type"]
    token_tracker = state.get("_token_tracker")

    prompt_text = get_prompt("decompose")
    prompt = ChatPromptTemplate.from_template(prompt_text)
    result = _invoke_with_fallback(
        prompt,
        {"question": question, "question_type": question_type},
        token_tracker,
    ).strip()

    if result.upper().startswith("NONE"):
        logger.info("Query is single-topic, no decomposition needed")
        return {"question": question, "sub_questions": []}

    sub_questions = [line.strip() for line in result.split("\n") if line.strip()]
    sub_questions = sub_questions[:3]
    logger.info(
        f"Decomposed into {len(sub_questions)} sub-questions",
        extra={"sub_questions": sub_questions},
    )

    combined = question
    if sub_questions:
        combined = " ".join(sub_questions)

    return {"question": combined, "sub_questions": sub_questions}


def retrieve(state):
    logger.debug("Node: retrieve")
    question = state["question"]
    question_type = state["question_type"]

    with Timer("retrieve_documents"):
        documents = hybrid_search(question, question_type=question_type)

    logger.info(
        "Retrieval complete",
        extra={"query": question[:50], "doc_count": len(documents)},
    )
    return {"documents": documents, "question": question}


def grade_documents(state):
    logger.debug("Node: grade_documents")
    question = state["question"]
    documents = state["documents"]
    retry_count = state.get("retry_count", 0)
    token_tracker = state.get("_token_tracker")

    if retry_count >= 2 or not documents:
        logger.info("Max retries or no docs, proceeding to generate")
        return {
            "documents": documents,
            "question": question,
            "doc_grade": "RELEVANT" if documents else "IRRELEVANT",
        }

    formatted_docs = _format_docs(documents)
    prompt_text = get_prompt("grade_documents")
    prompt = ChatPromptTemplate.from_template(prompt_text)
    grade = (
        _invoke_with_fallback(
            prompt,
            {"question": question, "documents": formatted_docs},
            token_tracker,
        )
        .strip()
        .upper()
    )

    logger.info(f"Document grade: {grade}")
    return {
        "documents": documents,
        "question": question,
        "doc_grade": grade,
        "retry_count": retry_count,
    }


def rephrase_question(state):
    logger.debug("Node: rephrase_question")
    question = state["question"]
    question_type = state["question_type"]
    retry_count = state.get("retry_count", 0)
    session_id = state.get("session_id", "")
    token_tracker = state.get("_token_tracker")

    conversation_context = _build_conversation_block(session_id)
    prompt_text = get_prompt("rephrase")
    prompt = ChatPromptTemplate.from_template(prompt_text)
    rephrased = _invoke_with_fallback(
        prompt,
        {
            "question": question,
            "question_type": question_type,
            "conversation_context": conversation_context,
        },
        token_tracker,
    ).strip()

    logger.info(f"Rephrased: {rephrased}")
    return {"question": rephrased, "retry_count": retry_count + 1}


def should_rephrase(state) -> Literal["rephrase", "generate"]:
    doc_grade = state.get("doc_grade", "")
    retry_count = state.get("retry_count", 0)

    if "IRRELEVANT" in doc_grade and retry_count < 2:
        return "rephrase"
    return "generate"


def generate(state):
    logger.debug("Node: generate")
    question = state["question"]
    original_question = state.get("original_question", question)
    question_type = state["question_type"]
    documents = state["documents"]
    session_id = state.get("session_id", "")
    token_tracker = state.get("_token_tracker")

    user_language, user_type = _get_user_context(session_id)
    conversation_context = _build_conversation_block(session_id)
    citations = _extract_citations(documents)

    prompt_kwargs = {
        "question": question,
        "user_language": user_language,
        "user_type": user_type,
        "conversation_context": conversation_context,
    }

    if not documents and question_type in ("police_misconduct", "rights_complaint"):
        prompt_text = get_prompt("complaint_and_rights")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        prompt_kwargs["context"] = ""
        generation = _invoke_with_fallback(prompt, prompt_kwargs, token_tracker)
    elif not documents:
        prompt_text = get_prompt("no_docs")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        generation = _invoke_with_fallback(prompt, prompt_kwargs, token_tracker)
    elif question_type in ("police_misconduct", "rights_complaint"):
        prompt_text = get_prompt("complaint_and_rights")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        prompt_kwargs["context"] = _format_docs(documents)
        generation = _invoke_with_fallback(prompt, prompt_kwargs, token_tracker)
    else:
        prompt_text = get_prompt("generate")
        prompt = ChatPromptTemplate.from_template(prompt_text)
        prompt_kwargs["context"] = _format_docs(documents)
        prompt_kwargs["question_type"] = question_type
        generation = _invoke_with_fallback(prompt, prompt_kwargs, token_tracker)

    if session_id:
        session = get_session(session_id)
        session.add_message("user", original_question, question_type)
        session.add_message("assistant", generation, question_type)
        save_session(session)

    return {
        "documents": documents,
        "question": question,
        "original_question": original_question,
        "question_type": question_type,
        "generation": generation,
        "citations": citations,
    }


def grade_answer(state):
    logger.debug("Node: grade_answer")
    question = state["question"]
    original_question = state.get("original_question", question)
    documents = state["documents"]
    generation = state["generation"]
    token_tracker = state.get("_token_tracker")

    if not documents:
        return {"generation": generation, "answer_grade": "GOOD", "question": question}

    formatted_docs = _format_docs(documents)
    prompt_text = get_prompt("grade_answer")
    prompt = ChatPromptTemplate.from_template(prompt_text)
    grade = (
        _invoke_with_fallback(
            prompt,
            {
                "question": original_question,
                "documents": formatted_docs,
                "generation": generation,
            },
            token_tracker,
        )
        .strip()
        .upper()
    )

    logger.info(f"Answer grade: {grade}")
    return {"generation": generation, "answer_grade": grade, "question": question}


def regenerate_answer(state):
    logger.debug("Node: regenerate_answer")
    question = state["question"]
    original_question = state.get("original_question", question)
    documents = state["documents"]
    generation = state["generation"]
    answer_grade = state.get("answer_grade", "GOOD")
    session_id = state.get("session_id", "")
    token_tracker = state.get("_token_tracker")

    user_language, user_type = _get_user_context(session_id)
    context = _format_docs(documents) if documents else ""

    prompt_text = get_prompt("regenerate")
    prompt = ChatPromptTemplate.from_template(prompt_text)
    improved = _invoke_with_fallback(
        prompt,
        {
            "question": original_question,
            "generation": generation,
            "grade": answer_grade,
            "context": context,
            "user_language": user_language,
            "user_type": user_type,
        },
        token_tracker,
    ).strip()

    logger.info(f"Regenerated answer (was: {answer_grade})")
    return {
        "generation": improved,
        "answer_grade": "GOOD",
        "question": question,
        "documents": documents,
    }


def should_regenerate(state) -> Literal["regenerate", "end"]:
    grade = state.get("answer_grade", "GOOD")
    if grade in ("HALLUCINATION", "IRRELEVANT"):
        return "regenerate"
    return "end"


def _route_after_greeting(state) -> Literal["respond_greeting", "classify"]:
    if state.get("is_greeting", False):
        return "respond_greeting"
    return "classify"


def respond_greeting(state):
    logger.debug("Node: respond_greeting")
    session_id = state.get("session_id", "")
    if session_id:
        session = get_session(session_id)
        session.add_message("user", state["question"], "greeting")
        session.add_message("assistant", state["greeting_response"], "greeting")
        save_session(session)
    return {
        "generation": state["greeting_response"],
        "question": state["question"],
        "original_question": state["question"],
        "question_type": "greeting",
        "documents": [],
        "citations": [],
        "sub_questions": [],
        "answer_grade": "GOOD",
    }


workflow = StateGraph(GraphState)

workflow.add_node("check_greeting", check_greeting)
workflow.add_node("respond_greeting", respond_greeting)
workflow.add_node("classify", classify_question)
workflow.add_node("decompose", decompose_query)
workflow.add_node("retrieve", retrieve)
workflow.add_node("grade_documents", grade_documents)
workflow.add_node("rephrase", rephrase_question)
workflow.add_node("generate", generate)
workflow.add_node("grade_answer", grade_answer)
workflow.add_node("regenerate", regenerate_answer)

workflow.set_entry_point("check_greeting")
workflow.add_conditional_edges(
    "check_greeting",
    _route_after_greeting,
    {
        "respond_greeting": "respond_greeting",
        "classify": "classify",
    },
)
workflow.add_edge("respond_greeting", END)
workflow.add_edge("classify", "decompose")
workflow.add_edge("decompose", "retrieve")
workflow.add_edge("retrieve", "grade_documents")
workflow.add_conditional_edges(
    "grade_documents",
    should_rephrase,
    {
        "rephrase": "rephrase",
        "generate": "generate",
    },
)
workflow.add_edge("rephrase", "retrieve")
workflow.add_edge("generate", "grade_answer")
workflow.add_conditional_edges(
    "grade_answer",
    should_regenerate,
    {
        "regenerate": "regenerate",
        "end": END,
    },
)
workflow.add_edge("regenerate", END)

app = workflow.compile()


def get_answer(
    question: str,
    session_id: str = "default",
) -> tuple:
    is_valid, error_msg = validate_input(question)
    if not is_valid:
        return error_msg, {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }

    question = sanitize_input(question)

    cached = cache.get(question)
    if cached:
        answer, q_type, token_usage = cached
        return answer, token_usage

    token_tracker = TokenTracker()
    try:
        inputs: dict = {
            "question": question,
            "session_id": session_id,
            "_token_tracker": token_tracker,
        }
        last_output = None
        with Timer("full_pipeline"):
            for output in app.stream(inputs):  # type: ignore[arg-type]
                for key in output:
                    logger.debug(f"Node completed: {key}")
                    last_output = output[key]

        generation = last_output.get("generation", "") if last_output else ""
        citations = last_output.get("citations", []) if last_output else []
        question_type = (
            last_output.get("question_type", "general") if last_output else "general"
        )

        if citations:
            sources_section = "\n\n---\n**Sources:**\n"
            for c in citations:
                ref = f"[{c['index']}] {c['source']}"
                if c.get("page") and c["page"] != "Unknown":
                    ref += f", Page {c['page']}"
                if c.get("section"):
                    ref += f" (Section {c['section']}"
                    if c.get("rule"):
                        ref += f", Rule {c['rule']}"
                    ref += ")"
                sources_section += f"- {ref}\n"
            generation = generation.rstrip() + sources_section

        token_usage = {
            "prompt_tokens": token_tracker.prompt_tokens,
            "completion_tokens": token_tracker.completion_tokens,
            "total_tokens": token_tracker.total_tokens,
        }

        cache.set(question, generation, question_type, token_usage)

        return generation, token_usage
    except Exception as e:
        if is_quota_exhausted(e):
            logger.error("Quota exhausted")
            return QUOTA_EXHAUSTED_MSG, {
                "prompt_tokens": token_tracker.prompt_tokens,
                "completion_tokens": token_tracker.completion_tokens,
                "total_tokens": token_tracker.total_tokens,
            }
        logger.error(f"Agent error: {e}", exc_info=True)
        raise


async def aget_answer(
    question: str,
    session_id: str = "default",
) -> tuple:
    is_valid, error_msg = validate_input(question)
    if not is_valid:
        return error_msg, {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
        }

    question = sanitize_input(question)

    cached = cache.get(question)
    if cached:
        answer, q_type, token_usage = cached
        return answer, token_usage

    token_tracker = TokenTracker()
    try:
        inputs: dict = {
            "question": question,
            "session_id": session_id,
            "_token_tracker": token_tracker,
        }
        last_output = None
        with Timer("full_pipeline_async"):
            async for output in app.astream(inputs):  # type: ignore[arg-type]
                for key in output:
                    logger.debug(f"Async node completed: {key}")
                    last_output = output[key]

        generation = last_output.get("generation", "") if last_output else ""
        citations = last_output.get("citations", []) if last_output else []
        question_type = (
            last_output.get("question_type", "general") if last_output else "general"
        )

        if citations:
            sources_section = "\n\n---\n**Sources:**\n"
            for c in citations:
                ref = f"[{c['index']}] {c['source']}"
                if c.get("page") and c["page"] != "Unknown":
                    ref += f", Page {c['page']}"
                if c.get("section"):
                    ref += f" (Section {c['section']}"
                    if c.get("rule"):
                        ref += f", Rule {c['rule']}"
                    ref += ")"
                sources_section += f"- {ref}\n"
            generation = generation.rstrip() + sources_section

        token_usage = {
            "prompt_tokens": token_tracker.prompt_tokens,
            "completion_tokens": token_tracker.completion_tokens,
            "total_tokens": token_tracker.total_tokens,
        }

        cache.set(question, generation, question_type, token_usage)

        return generation, token_usage
    except Exception as e:
        if is_quota_exhausted(e):
            logger.error("Quota exhausted")
            return QUOTA_EXHAUSTED_MSG, {
                "prompt_tokens": token_tracker.prompt_tokens,
                "completion_tokens": token_tracker.completion_tokens,
                "total_tokens": token_tracker.total_tokens,
            }
        logger.error(f"Async agent error: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    answer, usage = get_answer("What is the fine for driving without a helmet?")
    print(f"\nAnswer: {answer}")
    print(f"Tokens: {usage}")
