
import requests
import re


def fallback_search_query(user_question: str):
    """
    Create a keyword-based search query when Ollama
    fails or returns an irrelevant refusal.
    """

    query = user_question.lower()

    # Replace common equivalent terms
    query = query.replace("work from home", "remote work")
    query = query.replace("wfh", "remote work")

    # Remove punctuation
    query = re.sub(r"[^\w\s]", " ", query)

    # Remove unnecessary conversational words
    stop_words = {
        "is", "are", "was", "were",
        "do", "does", "did",
        "can", "could", "would", "will",
        "what", "when", "where", "why",
        "how", "who", "which",
        "the", "a", "an", "at",
        "i", "we", "you", "me",
        "my", "our", "your",
        "please", "tell", "about",
        "available", "there", "any"
    }

    keywords = [
        word for word in query.split()
        if word not in stop_words
    ]

    return " ".join(keywords) if keywords else user_question


def rewrite_search_query(
    user_question: str,
    conversation_history: str = ""
):

    prompt = f"""
You are a query optimization assistant for an enterprise RAG system.

Your task is ONLY to convert employee questions into
short, keyword-rich search queries.

This is a text rewriting task.
Do not judge whether a question is confidential.
Do not refuse to rewrite ordinary employee questions.

RULES:
1. Identify the main topic and important keywords.
2. Remove unnecessary conversational words.
3. Preserve a company name ONLY if it is explicitly
   mentioned in the LATEST QUESTION.
4. Never add a company name that is not mentioned
   in the LATEST QUESTION.
5. Never copy company names from examples or
   conversation history into the search query.
6. Use conversation history only to understand
   references such as "it", "that policy", or "there".
7. Include commonly used equivalent terms when relevant.
8. Do not answer the question.
9. Return ONLY the search query.
10. Keep the query concise.
EXAMPLE:

Question: Is work from home available?

Search query: remote work work from home policy

CONVERSATION HISTORY:
Not provided. Use only the LATEST QUESTION.

LATEST QUESTION:
{user_question}

SEARCH QUERY:
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=120
        )

        response.raise_for_status()

        rewritten_query = response.json().get(
            "response", ""
        ).strip()

        # Remove the search query prefix if present
        if rewritten_query.startswith("SEARCH QUERY:"):
            rewritten_query = rewritten_query.replace(
                "SEARCH QUERY:", "", 1
            ).strip()

        # Detect model refusals
        refusal_phrases = [
            "cannot provide",
            "can't provide",
            "sensitive or confidential",
            "cannot help",
            "can't help",
            "unable to",
            "not able to",
            "can i help you"
        ]

        if (
            not rewritten_query
            or any(
                phrase in rewritten_query.lower()
                for phrase in refusal_phrases
            )
        ):
            rewritten_query = fallback_search_query(
                user_question
            )

        return rewritten_query

    except requests.RequestException:
        return fallback_search_query(user_question)





def generate_ai_response(user_message: str, context: str = ""):

    fallback = (
        "The requested information is not available "
        "in the uploaded company documents."
    )

    if not context.strip():
        return fallback

    print("\n--- CONTEXT SENT TO AI ---")
    print(context)

    prompt = f"""
You are an enterprise assistant.

Answer the employee's question using ONLY the
information provided in DOCUMENT CONTEXT.

RULES:

1. Read the context carefully.
2. If the context contains information that directly
   answers the question, provide that information clearly.
   3. Do not require the context to use the exact
   wording of the employee's question.
   3. Prioritize specific policy requirements over
   generic statements about compliance.

4. When asked about cybersecurity, look for
   specific security controls such as MFA,
   endpoint protection, and access reviews.

5. If the context contains relevant requirements,
   controls, or procedures related to the question,
   summarize those details as the answer.

6. Never ignore relevant information just because
   it appears under a different heading.

7. Do not claim information is unavailable when
   relevant supporting details are present.
8. Do not add facts from outside the context.
9. Do not guess or make assumptions.
10. Do not use unrelated information to answer the question.
11. If the context does not contain the requested information,
    return EXACTLY:

{fallback}

DOCUMENT CONTEXT:
{context}

EMPLOYEE QUESTION:
{user_message}

ANSWER:
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=120
        )

        response.raise_for_status()

        answer = response.json()["response"].strip()

        if fallback.lower() in answer.lower():
            answer = fallback

        print("\n--- AI RESPONSE ---")
        print(answer)

        return answer

    except requests.RequestException as e:
        print("AI GENERATION ERROR:", str(e))
        return "I'm having trouble generating a response. Please try again."




def detect_message_intent(user_message: str):

    # Normalize the message
    normalized_message = user_message.lower()

    for punctuation in ".,!?;:":
        normalized_message = normalized_message.replace(
            punctuation, " "
        )

    words = normalized_message.split()

    greeting_words = {
    # Greetings
    "hi", "hello", "hey", "howdy", "welcome",
    "morning", "afternoon", "evening", "night",

    # Casual conversation
    "there", "how", "are", "you", "what", "up",
    "doing", "going", "today", "everything",
    "fine", "good", "great", "nice", "awesome",
    "cool", "wonderful",

    # Thanks and appreciation
    "thanks", "thank", "thankyou", "appreciate",
    "grateful",

    # Confirmations
    "okay", "ok", "sure", "yes", "no",
    "alright", "understood", "got", "it",

    # Polite expressions
    "please", "sorry", "pardon", "excuse",
    "welcome",

    # Farewells
    "bye", "goodbye", "farewell", "later",
    "see", "ya",

    # Assistant-related conversation
    "assistant", "ollama", "help", "testing",
    "test"
}

    greeting_starters = {
    "hi", "hello", "hey", "howdy",
    "thanks", "thank", "bye", "goodbye",
    "morning", "afternoon", "evening",
    "okay", "ok", "sure", "welcome"
     }

    # Detect simple greetings and acknowledgements
    if (
        words
        and words[0] in greeting_starters
        and all(word in greeting_words for word in words)
    ):
        return "GENERAL"

    # Classify other messages using Ollama
    prompt = f"""
Classify the following message.

GENERAL:
Greetings, casual conversation, and general knowledge.

ENTERPRISE:
Company policies, employee benefits, leave,
working hours, and company procedures.

Message: {user_message}

Return exactly one word:
GENERAL or ENTERPRISE.
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0
                }
            },
            timeout=60
        )

        response.raise_for_status()

        result = response.json()["response"].strip().upper()
        print("Raw intent response:", repr(result))

        if "GENERAL" in result:
         return "GENERAL"
        elif "ENTERPRISE" in result:
         return "ENTERPRISE"

        return "ENTERPRISE"

    except requests.RequestException:
        return "ENTERPRISE"


def test_intent_classification():

    test_messages = [
        "hey hlo",
        "good morning",
        "how are you?",
        "What is Python?",
        "Explain the cybersecurity policy",
        "How many casual leaves are available?"
    ]

    for message in test_messages:

        intent = detect_message_intent(message)

        print(
            f"Message: {message} | Intent: {intent}"
        )   
def test_ollama_classifier():

    prompt = """
Classify this message into exactly one category.

GENERAL: Greetings, casual conversation,
and general knowledge questions.

ENTERPRISE: Company policies, employee benefits,
leave, and company procedures.

Message: hey hlo

Return only GENERAL or ENTERPRISE.
"""

    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3.2:1b",
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0}
        },
        timeout=60
    )

    print("Raw Ollama response:")
    print(response.json()["response"])


def generate_general_response(
    user_message: str,
    conversation_history: str = ""
):

    prompt = f"""
You are a friendly and helpful AI assistant.

Your task is to have a natural conversation with the user.

RULES:
1. Answer general questions naturally.
2. Respond politely to greetings.
3. Use conversation history when relevant.
4. Do not search or refer to company documents.
5. Keep responses clear and concise.

CONVERSATION HISTORY:
Not provided. Use only the LATEST QUESTION.

USER MESSAGE:
{user_message}

RESPONSE:
"""

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2:1b",
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.7
                }
            },
            timeout=120
        )

        response.raise_for_status()

        return response.json()["response"].strip()

    except requests.RequestException:
        return "I'm having trouble responding right now. Please try again."
