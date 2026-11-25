
from openai import OpenAI
from ragas.llms import llm_factory
from ragas.embeddings import HuggingFaceEmbeddings



# Ollama configuration
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL = "qwen2.5:1.5b"


# Connect to the local Ollama server
client = OpenAI(
    api_key="ollama",
    base_url=OLLAMA_BASE_URL,
    timeout=120
)


# Configure Ragas evaluation LLM
evaluator_llm = llm_factory(
    model=OLLAMA_MODEL,
    provider="openai",
    client=client,
    temperature=0
)
# Configure local embedding model for evaluation
evaluator_embeddings = HuggingFaceEmbeddings(
    model="all-MiniLM-L6-v2",
    use_api=False,
    device="cpu",
    normalize_embeddings=True
)